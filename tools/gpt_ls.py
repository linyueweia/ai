# -*- coding: utf-8 -*-
"""列出整盘镜像的分区表（GPT 优先，无 GPT 则按 MBR），并抽样判断文件系统类型。"""
import struct
import sys


def pread(f, off, n):
    f.seek(off)
    return f.read(n)


def fs_type_at(f, base, size):
    sb = pread(f, base + 1024, 1024)
    if len(sb) >= 0x38 + 2 and struct.unpack_from("<H", sb, 0x38)[0] == 0xEF53:
        return "ext2/3/4"
    head = pread(f, base, 512)
    if head[3:11] == b"EXFAT   ":
        return "exfat"
    if head[82:90] == b"FAT32   ":
        return "fat32"
    if head[54:62] == b"FAT16   ":
        return "fat16"
    if head[:11] == b"ANDROID!".ljust(11):
        return "android-boot"
    # rockchip idbloader / u-boot.itb 之类裸数据
    if head[:4] == b"\xd0\x0d\xfe\xed":
        return "FDT(dtb)"
    return "raw"


def main(path):
    f = open(path, "rb")
    f.seek(0, 2)
    total = f.tell()
    print("镜像: %s  %.2f GiB (%d bytes)" % (path, total / 2 ** 30, total))

    hdr = pread(f, 512, 92)
    if hdr[:8] != b"EFI PART":
        print("!! 无 GPT 头，按 MBR 解析")
        mbr = pread(f, 0, 512)
        print("MBR sig:", mbr[510:512].hex())
        for i in range(4):
            e = mbr[446 + 16 * i: 462 + 16 * i]
            if e[4] == 0:
                continue
            start, cnt = struct.unpack_from("<II", e, 8)
            print(" p%d type=0x%02x start=%d (%d MB) count=%d (%.1f MB)"
                  % (i + 1, e[4], start, start * 512 // 2 ** 20, cnt, cnt * 512 / 2 ** 20))
        return

    plba = struct.unpack_from("<Q", hdr, 72)[0]
    n = struct.unpack_from("<I", hdr, 80)[0]
    esz = struct.unpack_from("<I", hdr, 84)[0]
    tbl = pread(f, plba * 512, n * esz)
    print("GPT: %d 项, entry=%d, 表在 LBA %d" % (n, esz, plba))
    print("%-3s %-38s %12s %12s %10s %10s  %s"
          % ("#", "name", "first_lba", "last_lba", "offset", "size", "fs/type-guess"))
    for i in range(n):
        e = tbl[i * esz:(i + 1) * esz]
        if e[:16] == b"\0" * 16:
            continue
        first, last = struct.unpack_from("<QQ", e, 32)
        if last < first:
            continue
        nm = e[56:128].decode("utf-16-le", "replace").split("\x00")[0]
        base = first * 512
        size = (last - first + 1) * 512
        guess = fs_type_at(f, base, size)
        print("%-3d %-38s %12d %12d %10.2fM %10.2fM  %s"
              % (i + 1, nm, first, last, base / 2 ** 20, size / 2 ** 20, guess))
        print("      partuuid/tyguid=%s" % e[:16].hex())
    f.close()


if __name__ == "__main__":
    main(sys.argv[1])
