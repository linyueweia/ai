# fnos/u-boot —— 第三方 fnOS 的 AI-733 loader（实测能启动本板）

| 项 | 值 |
|---|---|
| 来源镜像 | `fnnas_rockchip_ai-733_k6.18.18_2026.09.23.zip` → `.img`（6,996,099,072 B） |
| 系统 | fnOS v1.1.31，内核 `6.18.18` |
| 设备 | AI-733（RK3588 / 8 GiB LPDDR4X / 128 GB eMMC） |
| 状态 | **实机可启动**（冷启动唯一已知障碍是 `boot_targets` 顺序，见 `meta/boot-hang-boot-targets.md`，与 loader 本身无关） |

这是本仓第三条 loader 线。`armbian/` 与 `vendor/` 两条线都不能启动这块板，
而这一条能 —— 差别不在 DDR blob 开头，而在 **SPL 自己的设备树板名**。

## 1. 与前两条线的关键差异

| | SPL DTB `model` | SPL DTB `compatible` | 结果 |
|---|---|---|---|
| `armbian/u-boot` | `Radxa ROCK 5 ITX` | `radxa,rock-5-itx` | 上电即死 |
| `vendor/u-boot` | `Rockchip RK3588 Evaluation Board` | `rockchip,rk3588-evb` | 上电即死 |
| **`fnos/u-boot`（本目录）** | **`Radxa ROCK 5 ITX`** | **`radxa,rock-5-itx`** | **能启动** |

注意 `armbian` 与本件的 SPL DTB 板名**相同**，但 SPL/U-Boot proper 是不同构建：

- `armbian`：`U-Boot SPL 2026.04_armbian`（DDR `v1.20-b8ce94f14b`，另一颗）
- `fnos`（本件）：`U-Boot SPL 2017.09_armbian-2017.09-S3f41-Pdfdd-H967e-Ve308-Bbf55-R448a (Nov 19 20…)`
                    DDR `v1.18-9fa84341ce`
- `vendor`：`2017.09` 系但 SPL DTB 是 EVB 通用件

也就是说：**「2017.09_armbian + DDR v1.18-9fa84341ce + rock-5-itx SPL dtb」这个组合才是这块板能起来的那一颗**。
DDR blob 闭源，不能从源码重建，所以本仓对它只做**原样切片**，不做任何重编。

## 2. 目录内容

```
fnos/u-boot/
├── loader-16m.bin          16 MiB，整盘 [0x0, 0x1000000) 原样（用户主取件）
├── idbloader.img           0x8000..0x56464 = 320,612 B（RKNS 头 + DDR + SPL + 内嵌 SPL dtb）
├── idbloader-spl.dtb       idbloader 尾部内嵌的 SPL 设备树（5,132 B）
├── idbloader-spl.dts       上述 dtb 的反编译
├── u-boot.itb              0x800000..0x96a839 = 1,484,857 B（FIT + external data）
└── fit/
    ├── u-boot.bin          U-Boot proper，1,199,592 B，load 0x200000
    ├── bl31.bin            TF-A BL31，204,860 B，load 0x40000
    ├── atf-2.bin           36,864 B，load 0xff100000
    ├── atf-3.bin           24,576 B，load 0xf0000
    ├── fdt-1.dtb           U-Boot 控制 DTB，16,441 B
    ├── fdt-1.dts           上述 dtb 的反编译
    └── fit-structure.dts   FIT 结构（含逐段 sha256）
```

## 3. 切片边界怎么定的（都是硬证据，不是估算）

### 3.1 idbloader

- `RKNS` 魔数在 `0x8000`，头表 `0x800` 字节，代码从 `0x8800` 起；
- 内嵌 SPL dtb 在 `0x55058`，`totalsize = 5132`，末尾落在 **`0x56464`**；
- `0x56464` 起直到 `0x800000` 是 **8,035,229 B 连续 `0x00`**，没有任何 `0xFF` 填充，
  所以「idbloader 止于内嵌 dtb 末尾」有唯一解。

### 3.2 u-boot.itb

`0x800000` 处 FIT `totalsize` 只有 **1971 B** —— 这是 Rockchip 的 **external data** 模式：
FIT 结构在前，真数据按 `data-offset` 追加在后，且 **`data-offset` 相对 `FIT 头 + 0x800`**。

| 段 | data-offset | data-size | 绝对范围 |
|---|---|---|---|
| uboot | `0x000000` | 1,199,592 | `0x800800..0x9255e8` |
| atf-1 | `0x124e00` | 204,860 | `0x925600..0x95763c` |
| atf-2 | `0x157000` | 36,864 | `0x957800..0x960800` |
| atf-3 | `0x160000` | 24,576 | `0x960800..0x966800` |
| fdt | `0x166000` | 16,441 | `0x966800..0x96a839` |

基址取 `0x800800`（而不是 `0x800000`）是**用 FIT 内自带 hash 段反证出来的**：
五段实测 sha256 与 FIT `images/*/hash/value` 逐一相等，换成 `0x800000` / `0xa00` / `0x200` 都对不上。
`0x96a839` 之后到 16 MiB 全零。

> `0x166000 + 0x800 = 0x966800` 正是 FDT 魔数实测位置 —— 这也是 `data-offset` 相对 `+0x800` 的独立旁证。

## 4. 与 `meta/boot-hang-boot-targets.md` 的对应

那份文档记录的 FIT 五段哈希（`9db4275c13…` / `7612223b82…` / `70505bb764…` / `b2af21b504…` / `61f8f4cb0e…`）
与本目录 `fit/` 下五个文件**逐字节相同**，说明文档分析的镜像就是本目录的来源件，
两边可以互相引用而不必再各自取证。

该文档的结论仍然成立且**与 loader 无关**：

```
boot_targets=usb0 mmc1 nvme0 nvme1 scsi0 mmc0 mtd2 mtd1 mtd0 pxe dhcp
                              ^^^^ eMMC 在第六位，nvme0 探测卡死 → 永远走不到 mmc0
```

修法是改两个 512 B 扇区（env 串 + FIT 内 uboot sha256），细节见该文档。
本目录的 `loader-16m.bin` 是**未打补丁的原件**，作为对照基线保留。

## 5. 校验

`meta/SHA256SUMS` 已含本目录全部文件。抽查：

```
3632dab7f0267ca3f1b0be3900a529ab4bf66b7132508172e2751eb4f473aa4d  fnos/u-boot/loader-16m.bin
f0492a5c2501aaf3c30f1a7d15a3010091ab6dccd541ba1b94cb44d7f8b8354f  fnos/u-boot/idbloader.img
6cdfe0100133f0fdce23f1a6259699225b01a7fabdb8955576a2cb8fed15594f  fnos/u-boot/u-boot.itb
```

## 6. 使用注意

- **不要**把本件与 `armbian/` 或 `vendor/` 的 idbloader / itb 混搭：SPL 与 DDR 参数是一体的。
- 本件默认环境是 `fdtfile=rockchip/rk3588-rock-5-itx.dtb`、`soc=rockchip`、`bootdelay=0`，
  **必须**由启动分区里的 `boot.scr` / `armbianEnv.txt` 覆盖（飞牛侧见 `ai-ff` 仓的 `refs/fnos-boot/`）。
- 环境是 `CONFIG_ENV_IS_NOWHERE`，`saveenv` 写不进去；要改默认值只能改二进制里的字符串（长度不变则哈希可重算）。
