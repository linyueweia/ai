# -*- coding: utf-8 -*-
"""ai-733 提取器：从整盘镜像里取出设备树与 U-Boot，并反编译成 DTS。

用法:
    python extract.py <镜像.img> <输出目录> [--tag=armbian|vendor]

做的事:
  1. 解析 GPT，定位 ext4 rootfs
  2. 从 rootfs 取 /boot 下的 dtb、启动脚本、内核 config
  3. 从镜像头部裸区切出 idbloader（0x8000）与 u-boot.itb（0x800000），
     并按 FIT 的 data-offset/data-size 再切出 u-boot 本体、bl31、控制 dtb
  4. 用 fdt2dts 把每个 dtb 反编译成 dts
  5. 写 meta/SHA256SUMS 与 meta/report.txt
"""
import fnmatch
import hashlib
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"D:\Hermes\tools")

import ai733_ext4 as E
import fdt2dts

FDT_MAGIC = b"\xd0\x0d\xfe\xed"

# Armbian rockchip 的裸区布局（扇区 / 字节双写便于核对）
IDB_OFF = 0x8000      # sector 64  —— idbloader（DDR init + TPL/SPL）
ITB_OFF = 0x800000    # sector 16384 —— u-boot.itb（FIT: bl31 + u-boot + 控制 dtb）


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def pread(f, off, n):
    f.seek(off)
    return f.read(n)


def gpt(f):
    hdr = pread(f, 512, 92)
    if hdr[:8] != b"EFI PART":
        raise SystemExit("无 GPT（此镜像不是 GPT 整盘）")
    plba = struct.unpack_from("<Q", hdr, 72)[0]
    n = struct.unpack_from("<I", hdr, 80)[0]
    esz = struct.unpack_from("<I", hdr, 84)[0]
    tbl = pread(f, plba * 512, n * esz)
    parts = []
    for i in range(n):
        e = tbl[i * esz:(i + 1) * esz]
        if e[:16] == b"\0" * 16:
            continue
        first, last = struct.unpack_from("<QQ", e, 32)
        if last < first:
            continue
        nm = e[56:128].decode("utf-16-le", "replace").split("\x00")[0]
        parts.append({"no": i + 1, "name": nm, "first": first, "last": last,
                      "off": first * 512, "size": (last - first + 1) * 512})
    return parts


def tail_trim(f, base, limit, fill=(0xff, 0x00)):
    """返回从 base 起、到最后一段非 fill 数据为止的长度（用于切裸放镜像）。"""
    keep = 0
    step = 4096
    off = base
    end = base + limit
    while off < end:
        b = pread(f, off, step)
        if not b:
            break
        if any(c not in fill for c in b):
            keep = off + len(b) - base
        off += step
    return keep


def fit_images(f, base):
    """读 FIT 头，返回 (总长, {name: (data_offset, data_size, 描述)})。"""
    blob = pread(f, base, 4096)
    if blob[:4] != FDT_MAGIC:
        return None
    total = struct.unpack_from(">I", blob, 4)[0]
    head = pread(f, base, total)
    root, rsv, info = fdt2dts.parse(head)

    def walk(node, prefix=""):
        for ch in node.children:
            p = prefix + "/" + ch.name
            yield p, ch
            for x in walk(ch, p):
                yield x

    imgs = {}
    for path, node in walk(root):
        if path.startswith("/images/"):
            rest = path[len("/images/"):]
            if "/" in rest:
                continue  # 只取 images 的直接子节点
            props = dict(node.props)
            dsz = props.get("data-size")
            dof = props.get("data-offset")
            if dsz is None:
                continue
            n = struct.unpack(">I", dsz)[0] if len(dsz) == 4 else 0
            o = struct.unpack(">I", dof)[0] if dof and len(dof) == 4 else 0
            desc = props.get("description", b"").split(b"\x00")[0].decode("utf-8", "replace")
            imgs[rest] = (o, n, desc)
    return total, imgs, root, rsv


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as w:
        w.write(data)
    return len(data)


def carve(f, base, out, limit):
    n = tail_trim(f, base, limit)
    # 上游一般按 4KB 对齐烧写，取整到 512 边界即可（末尾填充无意义）
    data = pread(f, base, n)
    write(out, data)
    return n


def dts_of(dtb_path, dts_path, header=None):
    blob = open(dtb_path, "rb").read()
    root, rsv, info = fdt2dts.parse(blob)
    txt = fdt2dts.to_dts(root, rsv, header_comment=header)
    write(dts_path, txt.encode("utf-8"))
    return txt


def spl_dtb(f, base, limit, outdir, log):
    """切出 idbloader（RKNS）末尾内嵌的 SPL 设备树并反编译。

    DDR 初始化 + U-Boot SPL 是**两段裸二进制直接拼接**，SPL 自身带一棵
    极小的、只够 SPL 阶段 probe 的设备树（model 往往就是构建时用的模板
    板）。它决定了 SPL 认哪种内存/串口，是判断「loader 到底给谁编的」的
    最直接证据。
    """
    if pread(f, base, 4) != b"RKNS":
        return None
    blob = pread(f, base, limit)
    o = blob.find(FDT_MAGIC)
    if o < 0:
        return None
    sz = struct.unpack_from(">I", blob, o + 4)[0]
    dtb = blob[o:o + sz]
    dst = os.path.join(outdir, "idbloader-spl.dtb")
    write(dst, dtb)
    root, rsv, _ = fdt2dts.parse(dtb)
    model = dict(root.props).get("model", b"").split(b"\x00")[0].decode("utf-8", "replace")
    dts_of(dst, os.path.join(outdir, "idbloader-spl.dts"),
           "idbloader.img 内嵌的 SPL 设备树（model = %s）" % model)
    log("  idbloader-spl.dtb 相对偏移 %#x  %d bytes  model=%s" % (o, sz, model))
    return o, sz


def main():
    img, out = sys.argv[1], sys.argv[2]
    tag = "armbian"
    for a in sys.argv[3:]:
        if a.startswith("--tag="):
            tag = a.split("=", 1)[1]
    f = open(img, "rb")
    f.seek(0, 2)
    total_bytes = f.tell()
    report = []

    def log(s):
        print(s)
        report.append(s)

    log("镜像: %s  %d bytes (%.2f GiB)  tag=%s" % (img, total_bytes, total_bytes / 2 ** 30, tag))

    # ---- 1. 分区表 ----
    parts = gpt(f)
    log("\n== GPT ==")
    for p in parts:
        log("  p%d %-12s first=%-8d last=%-8d off=0x%-9x size=%.1f MiB"
            % (p["no"], p["name"], p["first"], p["last"], p["off"], p["size"] / 2 ** 20))
    rootp = max(parts, key=lambda x: x["size"])
    log("  rootfs = p%d @ %#x" % (rootp["no"], rootp["off"]))

    # ---- 2. rootfs 里的 dtb / 启动件 ----
    ex = E.Ext4(img, rootp["off"])
    glob = "rk3588-ai-733*"
    for a in sys.argv[3:]:
        if a.startswith("--dtb-glob="):
            glob = a.split("=", 1)[1]
    want = []
    for p, ino, k, sz in ex.walk():
        if k != "file":
            continue
        low = p.lower()
        if low.endswith(".dtb") or low.endswith(".dtbo"):
            base_nm = os.path.basename(p)
            direct_boot = p.startswith("/boot/") and p.count("/") == 2
            if fnmatch.fnmatch(base_nm.lower(), glob.lower()) or direct_boot:
                want.append(p)
        elif p in ("/boot/armbianEnv.txt", "/boot/boot.cmd", "/boot/boot.scr",
                   "/boot/extlinux/extlinux.conf", "/etc/os-release"):
            want.append(p)
        elif "/boot/config-" in p:
            want.append(p)
    log("\n== rootfs 内目标文件 %d 个 ==" % len(want))

    dtb_dir = os.path.join(out, "dts", "dtb")
    for p in want:
        rel = p.lstrip("/").replace("/", os.sep)
        dst = os.path.join(out, "boot", rel) if not p.lower().endswith((".dtb", ".dtbo")) \
            else os.path.join(dtb_dir, os.path.basename(p))
        data = ex.read_file(ex.resolve(p))
        write(dst, data)
        log("  %-70s %9d" % (p, len(data)))

    # ---- 3. 裸区：idbloader / u-boot.itb ----
    log("\n== 裸区 ==")
    idb = os.path.join(out, "u-boot", "idbloader.img")
    n = carve(f, IDB_OFF, idb, ITB_OFF - IDB_OFF)
    log("  idbloader.img  @0x%x  %d bytes  head=%s"
        % (IDB_OFF, n, pread(f, IDB_OFF, 8).hex()))
    spl_dtb(f, IDB_OFF, n, os.path.join(out, "u-boot"), log)

    itb = os.path.join(out, "u-boot", "u-boot.itb")
    fit = fit_images(f, ITB_OFF)
    if fit:
        total, imgs, root, rsv = fit
        log("  FIT 头 %d bytes, images=%d" % (total, len(imgs)))
        base = ITB_OFF + total  # 数据紧跟 FIT 头
        # 用 fdt-* 载荷反推真实基址（fdt 载荷本身以 FDT 魔数开头，最可靠）
        cand = None
        for name, (o, sz, desc) in sorted(imgs.items(), key=lambda kv: kv[1][0]):
            if not name.startswith("fdt"):
                continue
            for guess in (ITB_OFF + total, ITB_OFF, ITB_OFF + 0x1000):
                if pread(f, guess + o, 4) == FDT_MAGIC:
                    cand = guess
                    break
            if cand:
                break
        if cand:
            base = cand
        end = max(o + sz for o, sz, _ in imgs.values()) + base
        log("  数据基址 = %#x, itb 末端 = %#x (%d bytes)" % (base, end, end - ITB_OFF))
        write(itb, pread(f, ITB_OFF, end - ITB_OFF))
        for name, (o, sz, desc) in sorted(imgs.items(), key=lambda kv: kv[1][0]):
            ext = ".dtb" if name.startswith("fdt") else ".bin"
            dst = os.path.join(out, "u-boot", "fit", name + ext)
            write(dst, pread(f, base + o, sz))
            log("    %-8s off=0x%-8x size=%-8d %s" % (name, o, sz, desc))
        # 控制 dtb 反编译
        for name in imgs:
            if name.startswith("fdt"):
                d = os.path.join(out, "u-boot", "fit", name + ".dtb")
                dts_of(d, os.path.join(out, "u-boot", "fit", name + ".dts"),
                       "U-Boot 控制设备树（FIT fdt-%s，来自 u-boot.itb）" % name)
    else:
        log("  !! 0x%x 处不是 FIT" % ITB_OFF)

    # ---- 4. 反编译全部板级 dtb ----
    log("\n== 反编译 ==")
    for name in sorted(os.listdir(dtb_dir)) if os.path.isdir(dtb_dir) else []:
        if not name.endswith(".dtb"):
            continue
        src = os.path.join(dtb_dir, name)
        try:
            dts_of(src, src[:-4] + ".dts",
                   "%s ← 反编译自 %s（fdt2dts）" % (name[:-4] + ".dts", name))
            log("  ok  %s (%d bytes dtb)" % (name, os.path.getsize(src)))
        except Exception as e:
            log("  !!  %s: %s" % (name, e))

    # ---- 5. 校验和 + 报告 ----
    sh = []
    for dirpath, _dn, fns in os.walk(out):
        for fn in sorted(fns):
            if fn in ("SHA256SUMS", "report.txt"):
                continue
            p = os.path.join(dirpath, fn)
            rel = os.path.relpath(p, out).replace(os.sep, "/")
            sh.append("%s  %s" % (sha256(p), rel))
    write(os.path.join(out, "meta", "SHA256SUMS"), ("\n".join(sh) + "\n").encode())
    write(os.path.join(out, "meta", "report-%s.txt" % tag),
          ("\n".join(report) + "\n").encode())
    print("\n完成：%d 个文件有校验和" % len(sh))


if __name__ == "__main__":
    main()
