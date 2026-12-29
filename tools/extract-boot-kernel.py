#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 AI733 原厂整盘镜像的 boot FIT 中提取 kernel / DTB / resource。

输入是用户本地的原厂镜像（默认整个 .img，也支持只包含 GPT + boot 分区的截断镜像）；
不会修改输入镜像，也不会把原厂二进制提交到仓库。

用法：
  python3 extract-boot-kernel.py ai733-debian-backup.img out/
  python3 extract-boot-kernel.py ai733-debian-backup.img out/ --modules --firmware

输出：
  out/boot/kernel-Image       FIT images/kernel
  out/boot/fdt.dtb            FIT images/fdt（板级设备树）
  out/boot/resource.img       FIT images/resource（如果有）
  out/boot/fit-structure.dts  FIT 结构（可读）
  out/meta/report.txt         分区、FIT 节点、hash 校验、内核版本
  out/rootfs-modules/...      --modules 时提取 /lib/modules
  out/rootfs-firmware/...     --firmware 时提取常见固件目录

依赖：本目录的 fdt2dts.py、ext4_reader.py（纯 Python，无第三方包）。
"""
import argparse
import hashlib
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fdt2dts
from ext4_reader import Ext4, S_IFMT, S_IFDIR, S_IFLNK, S_IFREG

FDT_MAGIC = b"\xd0\x0d\xfe\xed"


def pread(f, off, n):
    f.seek(off)
    return f.read(n)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def write(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as w:
        w.write(data)
    return len(data)


def parse_gpt(f):
    """返回 (分区列表, 分区表位置描述)。分区名来自 GPT（UTF-16LE）。"""
    f.seek(0, 2)
    fsize = f.tell()
    hdr = pread(f, 512, 92)
    if hdr[:8] != b"EFI PART":
        # 少数镜像对齐到 4K 扇区
        hdr = pread(f, 4096, 92)
        if hdr[:8] != b"EFI PART":
            raise SystemExit("找不到 GPT 头（偏移 512/4096 都不是 EFI PART）")
        plba = struct.unpack_from("<Q", hdr, 72)[0]
        n = struct.unpack_from("<I", hdr, 80)[0]
        esz = struct.unpack_from("<I", hdr, 84)[0]
        tbl = pread(f, plba * 4096, n * esz)
    else:
        plba = struct.unpack_from("<Q", hdr, 72)[0]
        n = struct.unpack_from("<I", hdr, 80)[0]
        esz = struct.unpack_from("<I", hdr, 84)[0]
        tbl = pread(f, plba * 512, n * esz)
    parts = []
    for i in range(n):
        e = tbl[i * esz:(i + 1) * esz]
        if len(e) < 128 or e[:16] == b"\0" * 16:
            continue
        first, last = struct.unpack_from("<QQ", e, 32)
        if last < first:
            continue
        name = e[56:128].decode("utf-16-le", "replace").split("\x00")[0]
        parts.append({
            "index": i + 1,
            "name": name,
            "off": first * 512,
            "size": (last - first + 1) * 512,
        })
    if not parts:
        raise SystemExit("GPT 中没有分区")
    return parts, fsize


def parse_fit(f, off):
    """解析 FIT/FDT，返回 (总大小, images 列表, root, rsv, configurations)。"""
    hdr = pread(f, off, 40)
    if hdr[:4] != FDT_MAGIC:
        raise SystemExit("%#x 处不是 FDT/FIT（magic=%r）" % (off, hdr[:4]))
    total = struct.unpack_from(">I", hdr, 4)[0]
    blob = hdr + pread(f, off + 40, total - 40)
    root, rsv, _info = fdt2dts.parse(blob)
    imgs = []
    for node in root.children:
        if node.name != "images":
            continue
        for im in node.children:
            p = dict(im.props)
            size = struct.unpack(">I", p["data-size"])[0] if "data-size" in p else 0
            if "data-position" in p:
                pos = struct.unpack(">I", p["data-position"])[0]
            else:
                pos = struct.unpack(">I", p.get("data-offset", b"\0\0\0\0"))[0] + total
            desc = p.get("description", b"").split(b"\x00")[0].decode("utf-8", "replace")
            hashes = []
            for ch in getattr(im, "children", []):
                if not ch.name.startswith("hash"):
                    continue
                cp = dict(ch.props)
                algo = cp.get("algo", b"").split(b"\x00")[0].decode("ascii", "replace")
                hashes.append((ch.name, algo, cp.get("value", b"")))
            imgs.append({
                "name": im.name,
                "pos": pos,
                "size": size,
                "desc": desc,
                "hashes": hashes,
            })
    confs = []
    for node in root.children:
        if node.name != "configurations":
            continue
        for cf in node.children:
            confs.append((cf.name, dict(cf.props)))
    return total, imgs, root, rsv, confs


def check_hash(data, hashes):
    """校验 FIT image 的 hash-* 子节点；返回可读状态列表。"""
    status = []
    for name, algo, val in hashes:
        if algo not in ("sha256", "sha1", "md5"):
            status.append("%s:%s(跳过)" % (name, algo))
            continue
        digest = {
            "sha256": hashlib.sha256,
            "sha1": hashlib.sha1,
            "md5": hashlib.md5,
        }[algo](data).digest()
        ok = (digest == bytes(val))
        status.append("%s:%s=%s" % (name, algo, "OK" if ok else "MISMATCH"))
    return status


def guess_kernel_release(data):
    m = re.search(rb"Linux version ([^\x00\n]{1,160})", data[:4 << 20])
    if not m:
        return None
    return m.group(1).decode("utf-8", "replace")


def follow_path(ex, path):
    """解析 rootfs 路径，跟随符号链接（最多 8 层）。"""
    stack = [p for p in path.split("/") if p and p != "."]
    ino = 2
    hops = 0
    prefix = []
    while stack:
        part = stack.pop(0)
        if part == "..":
            if prefix:
                prefix.pop()
            ino = 2
            for q in prefix:
                nxt = None
                for nm, i2, _ft in ex.listdir(ino):
                    if nm == q:
                        nxt = i2
                        break
                if nxt is None:
                    return None
                ino = nxt
            continue
        found = None
        for nm, i2, _ft in ex.listdir(ino):
            if nm == part:
                found = i2
                break
        if found is None:
            return None
        raw = ex.inode(found)
        if ex.i_mode(raw) & S_IFMT == S_IFLNK:
            hops += 1
            if hops > 8:
                return None
            target = ex.read_file(found).decode("utf-8", "replace")
            if target.startswith("/"):
                prefix = []
                ino = 2
            tparts = [p for p in target.split("/") if p and p != "."]
            stack = tparts + stack
            continue
        prefix.append(part)
        ino = found
    return ino


def extract_tree(ex, path, out_root, report):
    """从 ext4 递归提取 path 下所有普通文件/符号链接。"""
    ino = follow_path(ex, path)
    if ino is None:
        report.append("  ! %s 不存在，跳过" % path)
        return 0, 0
    nfiles = 0
    nbytes = 0
    base = path.rstrip("/")
    for p, i2, kind, size in ex.walk(ino, base):
        if kind == "dir":
            continue
        dst = os.path.join(out_root, p.lstrip("/"))
        if kind == "file":
            data = ex.read_file(i2)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "wb") as w:
                w.write(data)
            nfiles += 1
            nbytes += len(data)
        elif kind == "link":
            target = ex.read_file(i2).decode("utf-8", "replace")
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            try:
                os.symlink(target, dst)
            except OSError:
                pass
        if nfiles and nfiles % 500 == 0:
            print("  ... %s: %d 个文件, %.1f MiB" % (path, nfiles, nbytes / 1048576.0))
    report.append("  %-24s %6d 个文件  %8.1f MiB" % (path, nfiles, nbytes / 1048576.0))
    return nfiles, nbytes


def find_rootfs(ex_parts, img_path):
    """按 GPT 名找 rootfs；否则扫描 ext4 超级块。"""
    for p in ex_parts:
        if p["name"].lower() in ("rootfs", "system"):
            return p
    with open(img_path, "rb") as f:
        for p in ex_parts:
            sb = pread(f, p["off"] + 1024, 1024)
            if len(sb) >= 0x38 + 2 and struct.unpack_from("<H", sb, 0x38)[0] == 0xEF53:
                return p
    return None


def main():
    ap = argparse.ArgumentParser(description="从 AI733 原厂镜像的 boot FIT 提取 kernel/DTB/resource")
    ap.add_argument("image", help="原厂整盘镜像（.img；不是 .img.gz）")
    ap.add_argument("outdir", help="输出目录")
    ap.add_argument("--boot-partition", default="boot", help="GPT 中 boot 分区名（默认 boot）")
    ap.add_argument("--modules", action="store_true", help="同时从 rootfs 提取 /lib/modules")
    ap.add_argument("--firmware", action="store_true", help="同时从 rootfs 提取常见 firmware 目录")
    ap.add_argument("--force", action="store_true", help="即使 FIT hash 不匹配也继续")
    args = ap.parse_args()

    out = args.outdir
    report = []

    def log(s):
        print(s)
        report.append(s)

    with open(args.image, "rb") as f:
        parts, fsize = parse_gpt(f)
        log("镜像: %s  %d bytes (%.2f GiB)" % (args.image, fsize, fsize / 2 ** 30))
        log("\n== GPT ==")
        for p in parts:
            log("  p%-2d %-12s off=%#12x size=%8.1f MiB" % (
                p["index"], p["name"], p["off"], p["size"] / 2 ** 20))

        boot = None
        for p in parts:
            if p["name"].lower() == args.boot_partition.lower():
                boot = p
                break
        if boot is None:
            raise SystemExit("GPT 中找不到 boot 分区 %r；可用分区：%s" %
                             (args.boot_partition, ", ".join(p["name"] for p in parts)))
        if boot["off"] >= fsize:
            raise SystemExit("boot 分区偏移 %#x 超出镜像大小 %#x（截断镜像？）" %
                             (boot["off"], fsize))

        total, imgs, root, rsv, confs = parse_fit(f, boot["off"])
        log("\n== boot FIT @%#x（头 %d 字节）==" % (boot["off"], total))
        for cname, cprops in confs:
            log("  config %s" % cname)
        write(os.path.join(out, "boot", "fit-structure.dts"),
              fdt2dts.to_dts(root, rsv, header_comment=(
                  "AI733 原厂 boot 分区 FIT 结构（由 extract-boot-kernel.py 解析）"
              )).encode("utf-8"))

        kernel_data = None
        for im in imgs:
            data = pread(f, boot["off"] + im["pos"], im["size"])
            if len(data) != im["size"]:
                raise SystemExit("FIT 节点 %s 数据越界（需要 %d 字节，实际 %d）" %
                                 (im["name"], im["size"], len(data)))
            hstatus = check_hash(data, im["hashes"])
            log("  %-10s pos=%#9x size=%-9d %s  %s" % (
                im["name"], im["pos"], im["size"], im["desc"], " ".join(hstatus)))
            if any(x.endswith("MISMATCH") for x in hstatus) and not args.force:
                raise SystemExit("FIT hash 不匹配：%s（用 --force 可强制继续）" % im["name"])
            if im["name"] == "kernel":
                kernel_data = data
                write(os.path.join(out, "boot", "kernel-Image"), data)
            elif im["name"] == "fdt":
                write(os.path.join(out, "boot", "fdt.dtb"), data)
            elif im["name"] == "resource":
                write(os.path.join(out, "boot", "resource.img"), data)
            else:
                # 其他段（ramdisk 等）也保留，方便手动检查
                write(os.path.join(out, "boot", "fit-%s.bin" % im["name"]), data)

        if kernel_data is None:
            raise SystemExit("boot FIT 中没有 images/kernel 节点")
        rel = guess_kernel_release(kernel_data)
        log("  kernel release: %s" % (rel or "（未在 Image 中找到 Linux version 串）"))
        log("  kernel SHA256: %s" % sha256(kernel_data))

        if args.modules or args.firmware:
            rootfs = find_rootfs(parts, args.image)
            if rootfs is None:
                log("\n== rootfs ==\n  ! 找不到 ext4 rootfs 分区，跳过模块/固件提取")
            else:
                log("\n== rootfs %s @%#x ==" % (rootfs["name"], rootfs["off"]))
                try:
                    ex = Ext4(args.image, rootfs["off"])
                except SystemExit as e:
                    log("  ! rootfs 不是可读 ext4：%s" % e)
                    ex = None
                if ex is not None:
                    if args.modules:
                        extract_tree(ex, "/lib/modules", os.path.join(out, "rootfs-modules"), report)
                    if args.firmware:
                        for p in ("/lib/firmware", "/usr/lib/firmware",
                                  "/vendor/etc/firmware", "/vendor/firmware"):
                            extract_tree(ex, p, os.path.join(out, "rootfs-firmware"), report)
                        # /lib/firmware 若是符号链接，上面已跟随；/usr/lib/firmware 可能重复，无妨

    write(os.path.join(out, "meta", "report.txt"), ("\n".join(report) + "\n").encode("utf-8"))
    print("\n完成，输出：%s" % out)


if __name__ == "__main__":
    main()
