# AI-733 冷启动卡死：不是内核/DTB 问题，是 U-Boot 的 boot_targets 顺序

日期：2026-12-10　设备：AI-733（RK3588，8 GiB LPDDR4X，128 GB eMMC）
镜像：`fnnas_rockchip_ai-733_k6.18.18_2026.09.23.img`（fnOS v1.1.31）

> 该镜像的完整 loader 切片（16 MiB 裸区、idbloader、u-boot.itb、FIT 各段）已归档到
> [`fnos/u-boot/`](../fnos/u-boot/README.md)，下文第 4 节的五段哈希与那里的 `fit/` 逐字节相同。

## 1. 现象

冷启动串口停在下面两行之后**再无任何输出**（等 170 秒也没有）：

```
Hit key to stop autoboot('CTRL+C'):  0
Device 0: unknown device
MMC: no card present
mmc_init: -123, time 0
```

前面 DDR / SPL / ATF / U-Boot 全部正常：

```
## Checking atf-1 0x00040000 ... sha256(7612223b82...) + OK
## Checking uboot 0x00200000 ... sha256(9db4275c13...) + OK
## Checking fdt 0x00324de8 ... sha256(61f8f4cb0e...) + OK
```

所以**不是** loader、DDR 参数、设备树或内核的问题。U-Boot 自己还有两处报错，但都是这套镜像的固有噪声、不致命：

```
RESC: No bootdev
Failed to load DTB, ret=-2
No valid DTB, ret=-22
Failed to get kernel dtb, ret=-22
```

（RESC 是 Rockchip 的 resource.img 机制，Armbian 系镜像本来就没有 resource 分区；`boot.scr` 会自己 `load` dtb，不依赖它。）

## 2. 根因

在 U-Boot 命令行里读出来的默认环境（`printenv`）：

```
bootcmd=run distro_bootcmd; boot_fit; bootrkp;
bootdelay=0
boot_targets=usb0 mmc1 nvme0 nvme1 scsi0 mmc0 mtd2 mtd1 mtd0 pxe dhcp
```

`boot_targets` 把 **eMMC 排在第六位**。实际次序：

1. `usb0` —— 无 U 盘，秒失败；
2. `mmc1` —— SD 槽没插卡，`mmc_init: -123`（ENOMEDIUM），秒失败；
3. `nvme0` —— `pci enum` + nvme 探测，**在 RK3588 上卡死**，永远走不到第 6 位的 `mmc0`。

而 eMMC 上的系统是完整的，`ls mmc 0:1` 一个不缺：

```
boot.scr 3906    uInitrd → uInitrd-6.18.18-trim    Image → vmlinuz-6.18.18-trim
dtb/             extlinux/                          armbianEnv.txt 187
```

手动 `run bootcmd`（把 `boot_targets` 改成 mmc0 优先后）立刻就能起：

```
switch to partitions #0, OK
mmc0(part 0) is current device
Scanning mmc 0:1...
Found U-Boot script /boot.scr
...
fnnas login:
```

顺带解释了「插着 SD 卡时能启动」：那时 `mmc1` 成功，从 SD 上的系统起来了，根本走不到 nvme。

## 3. 为什么不能用 saveenv

```
=> saveenv
Saving Environment to nowhere...
```

`CONFIG_ENV_IS_NOWHERE`：环境没有存储后端，`setenv` 只改 RAM，一断电就回到编译进 `.rodata` 的默认环境。要持久化只能改 U-Boot 二进制里的那段字符串。

## 4. 修复：改两个 512 字节扇区

FIT 布局（整盘偏移 8 MiB 起，组件 offset 相对 **FIT 头 + 0x800**）：

| 组件 | offset | size | sha256 前 8 字节 |
|---|---|---|---|
| uboot | `0x00000000` | 1,199,592 | `9db4275c133170a0` |
| atf-1 | `0x00124e00` | 204,860 | `7612223b82b911a5` |
| atf-2 | `0x00157000` | 36,864 | `70505bb764db81a6` |
| atf-3 | `0x00160000` | 24,576 | `b2af21b50499777f` |
| fdt | `0x00166000` | 16,441 | `61f8f4cb0e6e04dd` |

五条哈希与冷启动日志里 SPL 打印的完全一致 ⇒ eMMC 的 loader 区与镜像逐字节相同，可以精确改字节。

改动点（长度不变，仅 token 重排）：

```
boot_targets=usb0 mmc1 nvme0 nvme1 scsi0 mmc0 mtd2 mtd1 mtd0 pxe dhcp
boot_targets=mmc0 mmc1 usb0 nvme0 nvme1 scsi0 mtd2 mtd1 mtd0 pxe dhcp
             ^^^^^^^^^^^ 只把 mmc0 提到最前
```

| 写什么 | LBA | 扇区内偏移 | 字节数 |
|---|---|---|---|
| env 串 | `0x46C9` | `0x171` | 57（其中 24 字节真变） |
| FIT 内 uboot 的 sha256 | `0x4000` | `0x17C` | 32 |

新哈希 `5282136e6ddb368861bd5b46158e43bf85b57ca3639f682ba45bdf25e644c441`。

落盘方式（U-Boot 内，工具 `tools/fit-env-patch.py` 生成清单、`mw.b` 逐字节写）：

```
mmc dev 0
mmc read 0x2000000 0x46C9 1
md.b   0x2000000 0x200          # 写前整扇区比对，不符就中止
mw.b   0x2000171 0x6d 1 ...     # 只写有差异的字节
mmc write 0x2000000 0x46C9 1
mmc read 0x2000000 0x4000 1
md.b   0x2000000 0x200
mw.b   0x200017C 0x52 1 ...     # 32 字节新哈希
mmc write 0x2000000 0x4000 1
reset
```

热复位后 SPL 直接认新哈希，并且 `boot_targets` 第一项就是 mmc0：

```
## Checking uboot 0x00200000 ... sha256(5282136e6d...) + OK
switch to partitions #0, OK
mmc0(part 0) is current device
Scanning mmc 0:1...
Found U-Boot script /boot.scr
```

## 5. 回滚

env 串回到 `usb0 mmc1 ...`、FIT 哈希回到 `9db4275c133170a0...` 即可；原始 4 MiB loader 区就在上述镜像的 `0x800000..0xC00000`，`tools/fit-env-patch.py --out` 也能导出打过补丁的整段备用。

## 6. 遗留

- **冷启动（断电）尚未复验**，热复位已验证；环境在 eMMC 上，理论上等价。
- `nvme0` 为什么会卡死没有单独定位（可能是 `pci enum` 等链路训练无超时）。彻底一点的话应从 `boot_targets` 里直接删掉 nvme/scsi，但那会改变长度，需要连带改 FIT 的 totalsize 与各 offset，代价不值。
- 更根本的做法是换成自己编的 U-Boot（默认 `boot_targets=mmc0 mmc1 usb0`、`bootdelay=2`），但那是另一件事。
