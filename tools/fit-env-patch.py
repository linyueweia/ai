#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修改 Rockchip uboot.img（FIT）里 U-Boot 默认环境的 boot_targets，并同步修正 FIT 内的 sha256。

背景
----
飞牛（fnOS）AI-733 镜像的 U-Boot 默认环境是：

    bootcmd=run distro_bootcmd; boot_fit; bootrkp;
    bootdelay=0
    boot_targets=usb0 mmc1 nvme0 nvme1 scsi0 mmc0 mtd2 mtd1 mtd0 pxe dhcp

boot_targets 把 eMMC（mmc0）排在第六位。SD 槽没插卡时 mmc1 秒失败，下一个 nvme0 要
`pci enum`，在 RK3588 上会卡死 —— 永远轮不到 mmc0。表现就是冷启动停在

    MMC: no card present
    mmc_init: -123, time 0

之后再无输出。而 `saveenv` 返回 "Saving Environment to nowhere..."（CONFIG_ENV_IS_NOWHERE），
改环境无法持久化，只能改 .rodata 里的默认环境。

本工具做的事
------------
1. 解析 FIT，取 uboot 组件的 data-offset / data-size 与它那条 hash 值；
2. 在 uboot 载荷里找 `boot_targets=<旧值>`，换成同样长度的新值（只做 token 重排，
   长度不变，避免牵动别的东西）；
3. 重算 uboot 载荷 sha256，写回 FIT 的 hash 属性；
4. 输出「哪个扇区、扇区内偏移多少、改成什么字节」的清单，供 U-Boot 侧
   `mmc read` / `mw.b` / `mmc write` 精确落盘。

载荷基址
--------
FIT 头在 uboot 分区起点（如 8 MiB），但各组件 offset 相对的是 **FIT 头 + 0x800**，
不是 FIT 头本身。uboot 组件的 offset 是 0，若按 FIT 头算会把它自己算进 sha256，
哈希永远对不上 —— 反推办法：用 16 KiB 的 fdt 组件做滑动窗口暴力匹配基址。

用法
----
    python fit-env-patch.py <image> --old "usb0 mmc1 ..." --new "mmc0 mmc1 ..."
    python fit-env-patch.py <image>            # 不带参数则只打印现状，不写文件
"""
import argparse
import hashlib
import json
import struct
import sys


def parse_fdt(blob):
    """解析 FDT/FIT，返回 {路径: {属性: (值偏移, 值字节)}} 与节点顺序。"""
    (magic, total, off_struct, off_strings, off_rsv, ver, lastcomp,
     boot_cpuid, sz_str, sz_struct) = struct.unpack('>10I', blob[:40])
    if magic != 0xD00DFEED:
        raise ValueError('不是 FDT: %#x' % magic)
    end = off_struct + sz_struct
    off = off_struct
    stack, nodes, order = [], {}, []
    while off < end:
        tag = struct.unpack('>I', blob[off:off + 4])[0]
        if tag == 1:
            nend = blob.index(b'\0', off + 4)
            name = blob[off + 4:nend].decode()
            path = (stack[-1] + '/' + name) if stack else '/' + name
            stack.append(path)
            order.append(path)
            nodes.setdefault(path, {})
            off = (nend + 1 + 3) & ~3
        elif tag == 2:
            stack.pop()
            off += 4
        elif tag == 3:
            ln, nameoff = struct.unpack('>II', blob[off + 4:off + 12])
            send = blob.index(b'\0', off_strings + nameoff)
            pname = blob[off_strings + nameoff:send].decode()
            voff = off + 12
            nodes[stack[-1]][pname] = (voff, blob[voff:voff + ln])
            off = (voff + ln + 3) & ~3
        elif tag == 4:
            off += 4
        elif tag == 9:
            break
        else:
            raise ValueError('结构块异常 tag=%d @%#x' % (tag, off))
    return nodes, order


def find_fit_base(f, fit_guess, fdt_off, fdt_size, fdt_hash, span=0x200000):
    """用 fdt 组件的 sha256 反推载荷基址（FIT 头之后 0x800 处）。"""
    f.seek(fit_guess - span // 2)
    win = f.read(span * 2)
    lo = fit_guess - span // 2
    for base in range(fit_guess - span // 2, fit_guess + span // 2, 4):
        s = base + fdt_off - lo
        if s < 0 or s + fdt_size > len(win):
            continue
        if hashlib.sha256(win[s:s + fdt_size]).digest() == fdt_hash:
            return base
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('image')
    ap.add_argument('--fit', type=lambda x: int(x, 0), default=0x800000,
                    help='FIT 头在整盘镜像中的偏移，默认 0x800000（8 MiB）')
    ap.add_argument('--old', help='boot_targets 旧值（不含等号），用于定位')
    ap.add_argument('--new', help='boot_targets 新值，长度必须与 --old 相同')
    ap.add_argument('--out', help='可选：把打过补丁的 4 MiB loader 区整段写出')
    a = ap.parse_args()

    f = open(a.image, 'rb')
    f.seek(a.fit)
    fit_blob = f.read(0x10000)
    nodes, _ = parse_fdt(fit_blob)

    ub = nodes['//images/uboot']
    uoff = struct.unpack('>I', ub['data-offset'][1][:4])[0]
    usz = struct.unpack('>I', ub['data-size'][1][:4])[0]
    hvoff, hval = nodes['//images/uboot/hash']['value']
    fd = nodes['//images/fdt']
    foff = struct.unpack('>I', fd['data-offset'][1][:4])[0]
    fsz = struct.unpack('>I', fd['data-size'][1][:4])[0]
    fhash = nodes['//images/fdt/hash']['value'][1]

    base = find_fit_base(f, a.fit, foff, fsz, fhash)
    if base is None:
        print('[-] 找不到载荷基址（fdt 哈希匹配失败），镜像可能不是这块板的')
        return 1
    print('[+] 载荷基址 = FIT %+#x' % (base - a.fit))
    f.seek(base + uoff)
    pay = bytearray(f.read(usz))
    print('[+] uboot 组件 offset=%#x size=%d sha256=%s' % (uoff, usz, hashlib.sha256(bytes(pay)).hexdigest()[:16]))

    key = b'boot_targets='
    i = pay.find(key)
    if i < 0:
        print('[-] 载荷里没有 boot_targets')
        return 1
    e = pay.index(b'\0', i)
    cur = pay[i + len(key):e]
    print('[+] 当前 boot_targets = %r' % cur.decode('ascii', 'replace'))

    if not a.old or not a.new:
        print('[*] 只读模式，未做任何修改')
        return 0

    old, new = a.old.encode(), a.new.encode()
    if len(old) != len(new):
        print('[-] 新旧值长度不同（%d vs %d），会破坏载荷布局，拒绝' % (len(old), len(new)))
        return 1
    if bytes(cur) != old:
        print('[-] 镜像里的值不是 --old 给的那个，拒绝')
        return 1

    pay[i + len(key):e] = new
    new_hash = hashlib.sha256(bytes(pay)).hexdigest()
    print('[+] 新 boot_targets = %r' % new.decode())
    print('[+] 新 uboot sha256 = %s' % new_hash)

    env_abs = base + uoff + i + len(key)
    hash_abs = a.fit + hvoff
    plan = {
        'env': {'lba': env_abs // 512, 'off': env_abs % 512,
                'old': old.decode(), 'new': new.decode()},
        'hash': {'lba': hash_abs // 512, 'off': hash_abs % 512,
                 'old': hval.hex(), 'new': new_hash},
        'uboot_payload': {'file_off': base + uoff, 'size': usz,
                          'abs_lba': (base + uoff) // 512},
    }
    print(json.dumps(plan, indent=2))

    if a.out:
        f.seek(a.fit)
        area = bytearray(f.read(0x400000))
        area[hvoff:hvoff + 32] = bytes.fromhex(new_hash)
        rel = base + uoff - a.fit
        area[rel:rel + usz] = pay
        open(a.out, 'wb').write(area)
        print('[+] 已写出 %s (%d bytes)' % (a.out, len(area)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
