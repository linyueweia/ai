# -*- coding: utf-8 -*-
"""ai-733 厂商备份镜像（ai733-debian-backup.img.gz）提取器。

布局（Rockchip 厂商分区表，非 Armbian）：
  idbloader @0x8000 512 KiB 槽位 —— RKNS：DDR 初始化 + U-Boot SPL（末尾内嵌 SPL dtb）
  p1 uboot   @8MiB  4MiB   —— FIT: uboot / atf-1..3 / optee / U-Boot dtb（data-position 绝对偏移）
  p3 boot    @16MiB 64MiB  —— FIT: fdt（板级设备树）/ kernel / resource
  p8 rootfs  @250MiB      —— ext4，里面有 /root/current.dtb、/root/ai-733-original.dtb

用法:
    python extract_vendor.py <镜像> <输出目录> [--max-rootfs-read=8G]
"""
import hashlib
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"D:\Hermes\tools")

import ai733_ext4 as E
import fdt2dts

FDT_MAGIC = b"\xd0\x0d\xfe\xed"


def pread(f, off, n):
    f.seek(off)
    return f.read(n)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def write(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as w:
        w.write(data)
    return len(data)


def parse_fit(f, off):
    hdr = pread(f, off, 40)
    if hdr[:4] != FDT_MAGIC:
        raise SystemExit("0x%x 处不是 FDT/FIT" % off)
    total = struct.unpack_from(">I", hdr, 4)[0]
    blob = hdr + pread(f, off + 40, total - 40)
    root, rsv, info = fdt2dts.parse(blob)
    imgs = []
    for node in root.children:
        if node.name != "images":
            continue
        for im in node.children:
            p = dict(im.props)
            sz = struct.unpack(">I", p["data-size"])[0] if "data-size" in p else 0
            if "data-position" in p:
                pos = struct.unpack(">I", p["data-position"])[0]
            else:
                pos = struct.unpack(">I", p.get("data-offset", b"\0\0\0\0"))[0] + total
            desc = p.get("description", b"").split(b"\x00")[0].decode("utf-8", "replace")
            hv = p.get("hash", None)
            imgs.append({"name": im.name, "pos": pos, "size": sz, "desc": desc})
    # configs
    confs = []
    for node in root.children:
        if node.name != "configurations":
            continue
        for cf in node.children:
            confs.append((cf.name, dict(cf.props)))
    return total, imgs, root, rsv, confs


def dts_of(dtb, dts, header):
    blob = open(dtb, "rb").read()
    root, rsv, info = fdt2dts.parse(blob)
    write(dts, fdt2dts.to_dts(root, rsv, header_comment=header).encode("utf-8"))


def main():
    img, out = sys.argv[1], sys.argv[2]
    f = open(img, "rb")
    f.seek(0, 2)
    fsize = f.tell()
    report = []

    def log(s):
        print(s)
        report.append(s)

    log("镜像: %s  %d bytes (%.2f GiB, 可能是前段截断)" % (img, fsize, fsize / 2 ** 30))

    hdr = pread(f, 512, 92)
    if hdr[:8] != b"EFI PART":
        raise SystemExit("无 GPT")
    plba = struct.unpack_from("<Q", hdr, 72)[0]
    n = struct.unpack_from("<I", hdr, 80)[0]
    esz = struct.unpack_from("<I", hdr, 84)[0]
    tbl = pread(f, plba * 512, n * esz)
    parts = {}
    log("\n== 分区表 ==")
    for i in range(n):
        e = tbl[i * esz:(i + 1) * esz]
        if e[:16] == b"\0" * 16:
            continue
        first, last = struct.unpack_from("<QQ", e, 32)
        if last < first:
            continue
        nm = e[56:128].decode("utf-16-le", "replace").split("\x00")[0]
        p = {"off": first * 512, "size": (last - first + 1) * 512, "first": first}
        parts[nm] = p
        log("  %-10s off=%#12x size=%8.1f MiB" % (nm, p["off"], p["size"] / 2 ** 20))

    # ---- idbloader（分区表之前，扇区 64）----
    # Rockchip 把 loader 落在 GPT 之前：0x8000 起一个 512 KiB 槽位。槽位里
    # 真实内容止于 SPL 内嵌 dtb 的末尾，其后是磁盘上从未写过的 0。这份备份
    # 里同一份内容在 0x8000 / 0x88000 / 0x108000 / 0x188000 / 0x208000
    # 各出现一次（逐字节相同），取第一份即可。
    IDB_OFF = 0x8000
    if pread(f, IDB_OFF, 4) == b"RKNS":
        slot = pread(f, IDB_OFF, 0x80000)
        doff = slot.find(FDT_MAGIC)
        if doff < 0:
            raise SystemExit("idbloader 里没找到内嵌 FDT")
        dsz = struct.unpack_from(">I", slot, doff + 4)[0]
        idb_n = doff + dsz
        log("\n== idbloader（RKNS）@%#x ==" % IDB_OFF)
        write(os.path.join(out, "u-boot", "idbloader.img"), slot[:idb_n])
        log("  idbloader.img  %d bytes（槽位 512 KiB，%#x 之后全为 0）" % (idb_n, idb_n))
        dst = os.path.join(out, "u-boot", "idbloader-spl.dtb")
        write(dst, slot[doff:idb_n])
        root, rsv, _ = fdt2dts.parse(slot[doff:idb_n])
        model = dict(root.props).get("model", b"").split(b"\x00")[0].decode("utf-8", "replace")
        dts_of(dst, dst[:-4] + ".dts", "厂商 idbloader.img 内嵌的 SPL 设备树（model = %s）" % model)
        log("  idbloader-spl.dtb @%#x  %d bytes  model=%s" % (doff, dsz, model))
    else:
        log("\n== idbloader ==\n  @%#x 不是 RKNS，跳过" % IDB_OFF)

    # ---- p1 uboot ----
    if "uboot" in parts:
        off = parts["uboot"]["off"]
        total, imgs, root, rsv, confs = parse_fit(f, off)
        log("\n== p1 uboot FIT @%#x（头 %d 字节）==" % (off, total))
        for c in confs:
            log("  config %s: %s" % (c[0], {k: v[:40] for k, v in list(c[1].items())[:3]}))
        end = 0
        for im in imgs:
            ext = ".dtb" if im["name"].startswith("fdt") else ".bin"
            dst = os.path.join(out, "u-boot", "fit", im["name"] + ext)
            write(dst, pread(f, off + im["pos"], im["size"]))
            end = max(end, im["pos"] + im["size"])
            log("  %-8s pos=%#9x size=%-8d %s" % (im["name"], im["pos"], im["size"], im["desc"]))
        write(os.path.join(out, "u-boot", "u-boot.itb"), pread(f, off, end))
        log("  u-boot.itb 整段 = %d bytes" % end)
        write(os.path.join(out, "u-boot", "fit", "fit-structure.dts"),
              fdt2dts.to_dts(root, rsv, header_comment="p1 uboot 分区的 FIT 结构（厂商）").encode())
        for im in imgs:
            if im["name"].startswith("fdt"):
                dts_of(os.path.join(out, "u-boot", "fit", im["name"] + ".dtb"),
                       os.path.join(out, "u-boot", "fit", im["name"] + ".dts"),
                       "厂商 U-Boot 控制设备树（FIT images/%s）" % im["name"])

    # ---- p3 boot ----
    if "boot" in parts:
        off = parts["boot"]["off"]
        total, imgs, root, rsv, confs = parse_fit(f, off)
        log("\n== p3 boot FIT @%#x（头 %d 字节）==" % (off, total))
        write(os.path.join(out, "u-boot", "boot-fit-structure.dts"),
              fdt2dts.to_dts(root, rsv, header_comment="p3 boot 分区的 FIT 结构（厂商内核对）").encode())
        for im in imgs:
            log("  %-8s pos=%#9x size=%-9d %s" % (im["name"], im["pos"], im["size"], im["desc"]))
            if im["name"].startswith("fdt"):
                dst = os.path.join(out, "dts", "boot-fdt.dtb")
                write(dst, pread(f, off + im["pos"], im["size"]))
                dts_of(dst, os.path.join(out, "dts", "boot-fdt.dts"),
                       "板级设备树（厂商 boot 分区的 FIT images/fdt，原样反编译）")

    # ---- p8 rootfs 里的 dtb ----
    if "rootfs" in parts and parts["rootfs"]["off"] < fsize:
        off = parts["rootfs"]["off"]
        log("\n== rootfs ext4 @%#x ==" % off)
        ex = E.Ext4(img, off)
        cand = []
        for p, ino, k, sz in ex.walk():
            if k == "file" and (p.lower().endswith(".dtb") or p.lower().endswith(".dtbo")):
                cand.append(p)
        log("  dtb/dtb o 文件: %s" % (", ".join(cand) or "（无）"))
        for p in cand:
            nm = p.strip("/").replace("/", "_")
            dst = os.path.join(out, "dts", nm)
            write(dst, ex.read_file(ex.resolve(p)))
            try:
                dts_of(dst, dst + ".dts", "厂商 rootfs 内 %s（原样反编译）" % p)
            except Exception as e:
                log("  !! %s 反编译失败: %s" % (p, e))
        # 发行版信息
        for p in ("/etc/os-release", "/etc/debian_version", "/etc/hostname"):
            try:
                ino = ex.resolve(p)
                if ino:
                    write(os.path.join(out, "boot", p.strip("/").replace("/", "_")),
                          ex.read_file(ino))
            except Exception:
                pass

    sh = []
    for dirpath, _dn, fns in os.walk(out):
        for fn in sorted(fns):
            if fn in ("SHA256SUMS",) or fn.startswith("report-"):
                continue
            p = os.path.join(dirpath, fn)
            sh.append("%s  %s" % (sha256(p), os.path.relpath(p, out).replace(os.sep, "/")))
    write(os.path.join(out, "meta", "SHA256SUMS"), ("\n".join(sh) + "\n").encode())
    write(os.path.join(out, "meta", "report-vendor.txt"), ("\n".join(report) + "\n").encode())
    print("\n完成：%d 个文件" % len(sh))


if __name__ == "__main__":
    main()
