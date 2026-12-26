# ai — AI733 (RK3588) 设备树与 U-Boot 提取件

从三台 AI733 固件镜像里，把**设备树（DTS/DTB）**与 **U-Boot（idbloader / u-boot.itb / FIT 各段）**原样取出来，并反编译成可读的 DTS。

三条线：`armbian/`（Armbian 26.11.3）、`vendor/`（原厂 Debian 11）、**`fnos/`（第三方 fnOS，唯一实测能启动本板的 loader）**；另有后增的第四条线 `android/`（原厂 Android 12 导出镜像的硬件全部事实提取，见 §8）。

| 项目 | 值 |
|---|---|
| 板型 | `AI733 RK3588 Board` |
| **配置基准** | **`vendor/dts/boot-fdt.dtb`（原厂 Debian 出厂固件）** |
| 原厂 compatible | `rockchip,rk3588-evb7-lp4-v10`, `rockchip,rk3588`（沿用 RK 模板未改名）|
| Armbian compatible | `ai733,rk3588`, `rockchip,rk3588`（第三方移植所加）|
| SoC | Rockchip RK3588 (ARM64) |
| 内核 | `6.1.172-vendor-rk35xx`（两份镜像同一内核） |
| 序列号样例 | `INDUSTRK2025II0005` |

> **基准声明**：原厂 Debian 是这块板的出厂固件，**本仓一律以它为配置基准**。
> Armbian 那份是第三方移植（U-Boot 控制 dtb 自报 `rk3588-rock-5-itx`，
> `armbianEnv.txt` 里 `overlay_prefix=rock-5-itx`），虽有 `ai733,rk3588` 的名字，
> 却比原厂少 **151 个板级节点**。名字是 Armbian 的，配置是原厂的 ——
> 完整缺口清单见 [`meta/vendor-baseline.md`](meta/vendor-baseline.md)。

> 本仓只存**提取产物**，不含内核/根文件系统。所有二进制均按镜像里的偏移原样切出，可用 `meta/SHA256SUMS` 校验，并与 FIT 里记录的自校验 SHA-256 逐项对过（见下）。

---

## 1. 目录

```
armbian/                     Armbian 26.11.3（trixie）镜像
├── dts/rk3588-ai-733.dts     完整设备树（反编译，11773 行）
├── dts/rk3588-ai-733.dtb     原件 287,001 B
├── u-boot/idbloader.img      DDR 初始化 + U-Boot SPL，221,184 B（尾部 2 KiB 为 `0xFF` 填充）
├── u-boot/idbloader-spl.dtb  idbloader 里内嵌的 SPL 设备树（model = `Radxa ROCK 5 ITX`）
├── u-boot/idbloader-spl.dts  上述 dtb 的反编译
├── u-boot/u-boot.itb         FIT：U-Boot proper + BL31 + 控制 DTB
├── u-boot/fit/               上面 FIT 里切出来的各段（含 fdt-1.dts）
└── boot/                     armbianEnv.txt / boot.cmd / boot.scr / 内核 config / os-release

vendor/                      厂商 Debian 11 备份镜像（ai733-debian-backup.img.gz）
├── dts/
│   ├── boot-fdt.dts/.dtb          boot 分区 FIT 里的板级设备树（291,494 B）
│   ├── root_ai-733-original.dtb   rootfs 里 /root/ai-733-original.dtb（291,802 B）
│   ├── root_current.dtb           rootfs 里 /root/current.dtb（运行期 dump，294,912 B）
│   └── *.dts                      上述三份的反编译文本
├── u-boot/
│   ├── idbloader.img          DDR 初始化 + U-Boot SPL，304,602 B（`0x8000` 起，止于内嵌 dtb 末尾）
│   ├── idbloader-spl.dtb      idbloader 里内嵌的 SPL 设备树（model = `Rockchip RK3588 Evaluation Board`）
│   ├── idbloader-spl.dts      上述 dtb 的反编译
│   ├── u-boot.itb             p1 整段 2,289,101 B
│   ├── fit/                   uboot / atf-1..3 / **optee** / 控制 DTB + FIT 结构
│   └── boot-fit-structure.dts boot 分区内核 FIT 的结构
└── boot/                      os-release / debian_version / hostname

fnos/                        第三方 fnOS v1.1.31（内核 6.18.18）—— **唯一实测能启动本板的 loader**
└── u-boot/
    ├── loader-16m.bin        [0x0, 0x1000000) 整段 16 MiB 原样
    ├── idbloader.img         320,612 B（`0x8000` 起，止于内嵌 dtb 末尾）
    ├── idbloader-spl.dtb     内嵌 SPL 设备树（model = `Radxa ROCK 5 ITX`）
    ├── idbloader-spl.dts     上述 dtb 的反编译
    ├── u-boot.itb            1,484,857 B（FIT + **external data**）
    └── fit/                  uboot / atf-1..3 / 控制 DTB + FIT 结构（无 optee）

mcu/                         MCU 子系统（i2c4 @ 0x40，compatible innohi,mcu_s105）
├── armbian/ai733-mcu-poweroff.sh  Armbian 侧：关机时 i2c 发断电帧 + 硬盘驻停
├── vendor/mcu.service             原厂 unit
├── vendor/mcuDaemon.sh            原厂看门狗喂狗（60 秒超时）+ RTC 唤醒
└── dts/                           i2c4/MCU 节点片段 + gpio-innohi 全 15 子节点

tools/                       纯 Python 提取链（无 dtc、无 root、Windows 可跑）
├── extract.py                Armbian 镜像提取（GPT→ext4→dtb；裸区切 idbloader/ITB）
├── extract_vendor.py         厂商分区表镜像提取（uboot / boot / rootfs 三处）
├── ext4_reader.py            ext4 只读浏览/提取（走 extent 树）
├── fdt2dts.py                FDT→DTS 反编译器（对齐 dtc 输出风格）
├── compare_dtb.py             多份 dtb 结构/status/compatible/reg 对比
└── gpt_ls.py                  分区表速查

meta/                        SHA256SUMS / 提取报告 / 设备树对比报告
├── vendor-baseline.md       ★ 以原厂为准的基准文档：Armbian 缺的 151 节点逐组清单
└── dts-compare.md           四份 dtb 的结构/status/compatible 差异（基准 = 原厂 boot-FIT）
```

---

## 2. 镜像布局

### 2.1 `Armbian_26.11.3_ai-733_trixie_vendor_6.1.172_minimal.img`

整盘 2,034,237,440 B（1.89 GiB）。**只有一个 GPT 分区**，U-Boot 裸放在分区表之前：

| 区域 | 偏移 | 大小 | 内容 |
|---|---|---|---|
| idbloader | `0x8000`（扇区 64） | 221,184 B | 头 `RKNS`；内含 DDR 初始化 + U-Boot SPL（末尾 2 KiB 为 `0xFF` 烧写填充） |
| u-boot.itb | `0x800000`（扇区 16384） | 1,331,352 B | FIT，数据紧跟 2,560 B 的 FIT 头 |
| p1 `rootfs` | `0x1000000`（16 MiB） | 1,923 MiB | ext4，label `armbi_root`，`rootdev=UUID=314bc4d6-…` |

内核 6.1.172 与 `/boot/dtb-6.1.172-vendor-rk35xx/rockchip/` 下 283 个 dtb 都在这个 ext4 里；`armbianEnv.txt` 指定 `fdtfile=../rk3588-ai-733.dtb`，串口 `ttyS2,1500000`。

### 2.2 `ai733-debian-backup.img.gz`（厂商 Debian 11）

gz 是**多成员串接**，解压总量 >100 GiB（`userdata` 分区单独就 104 GiB），所以本次只解压前 16 GiB 取头部与 rootfs：

| 分区 | 偏移 | 大小 | 说明 |
|---|---|---|---|
| （loader，分区表之前） | `0x8000`（扇区 64） | 304,602 B | 头 `RKNS`；DDR 初始化 + U-Boot SPL；占 512 KiB 槽位，内容后全为 0；同一份内容在 `0x88000` / `0x108000` / `0x188000` / `0x208000` 又各出现一次（逐字节相同） |
| `uboot` | 8 MiB | 4 MiB | FIT：U-Boot 2017.09 / BL31 ×3 / OP-TEE / U-Boot dtb |
| `misc` | 12 MiB | 4 MiB | |
| `boot` | 16 MiB | 64 MiB | FIT：板级 **fdt** 291,494 B + kernel 39,059,968 B + resource |
| `private` / `private1` | 80 / 85 MiB | 5 / 5 MiB | |
| `recovery` | 90 MiB | 128 MiB | |
| `backup` | 218 MiB | 32 MiB | |
| `rootfs` | 250 MiB | 14 GiB | ext4（Debian 11 bullseye，hostname `linaro-alip`），`/root/` 下有两份 dtb |
| `oem` / `userdat1` / `private2` / `userdata` | 14.6 GiB 起 | … / 104 GiB | 未取 |

### 2.3 `fnnas_rockchip_ai-733_k6.18.18_2026.09.23.img`（第三方 fnOS）

整盘 6,996,099,072 B。GPT（128 项 PTE），loader 同样裸放在分区表之前：

| 区域 | 偏移 | 大小 | 内容 |
|---|---|---|---|
| idbloader | `0x8000` | 320,612 B | 头 `RKNS`；DDR **v1.18-9fa84341ce** + `U-Boot SPL 2017.09_armbian-…-S3f41-Pdfdd-H967e-Ve308-Bbf55-R448a` |
| u-boot.itb | `0x800000` | 1,484,857 B | FIT `totalsize=1971`，**external data** 模式，数据基址 `FIT头+0x800` |
| （未取） | `0x96a839` 起 | 至 16 MiB | 全 `0x00` |
| p1 | `0x1000000`（16 MiB） | — | fnOS 根分区，本仓未取（loader 之外不在提取范围） |

`0x800000` 处 FIT 的 `conf.description = "rk3588-rock-5-itx"`，默认环境 `fdtfile=rockchip/rk3588-rock-5-itx.dtb`、
`soc=rockchip`、`bootdelay=0` —— 所以板级 DTB 必须由启动分区自己的 `boot.scr` / `armbianEnv.txt` 覆盖，
不能指望 loader 默认值。详见 [`fnos/u-boot/README.md`](fnos/u-boot/README.md)。

---

## 3. U-Boot 明细

### 3.1 Armbian：`U-Boot 2026.04_armbian-2026.04-S88dc-Pa59d-Ha1ff-V2ffd-Bd800-R448a`

`u-boot.itb` 是 FIT（`description = "FIT image for U-Boot with bl31 (TF-A)"`），数据基址 `0x800a00`：

| image | 偏移 | 大小 | 载入地址 | 说明 |
|---|---|---|---|---|
| `u-boot` | `0x0` | 986,160 | `0x800000` | U-Boot proper（`u-boot/fit/u-boot.bin`） |
| `atf-1` | `0xf0e00` | 126,976 | `0x40000` | TF-A BL31 |
| `atf-2` | `0x10fe00` | 9,022 | `0x5f000` | |
| `atf-3` | `0x112200` | 8,192 | `0xff100000` | |
| `fdt-1` | `0x114200` | 197,784 | — | U-Boot 控制设备树，`rk3588-rock-5-itx` |

> U-Boot 的控制 DTB 是 **rock-5-itx**（Armbian 的通用 rk3588 构建），板级信息全部由内核侧的 `rk3588-ai-733.dtb` 提供 —— 这也是 `armbianEnv.txt` 里 `fdtfile` 存在的原因。

### 3.2 厂商：`U-Boot 2017.09`（Rockchip 分支，gcc 10.3.1 / 2021.07 工具链）

`p1 uboot` 是 FIT（`FIT Image with ATF/OP-TEE/U-Boot/MCU`），`data-position` 为分区内绝对偏移：

| image | 偏移 | 大小 | 载入地址 | 说明 |
|---|---|---|---|---|
| `uboot` | `0x1000` | 1,561,824 | `0x200000` | U-Boot proper |
| `atf-1` | `0x17e600` | 200,008 | `0x40000` | BL31（含 BL32 段） |
| `atf-2` | `0x1af400` | 24,576 | `0xf0000` | |
| `atf-3` | `0x1b5400` | 24,576 | `0xff100000` | |
| `optee` | `0x1bb400` | 465,304 | `0x8400000` | OP-TEE（Armbian 那份**没有**） |
| `fdt` | `0x22ce00` | 8,141 | — | U-Boot dtb，config 名 `rk3588-evb` |

厂商 U-Boot 的载入地址、控制 DTB（8 KiB 的 evb 最小集）与 Armbian 的都不同，两者**不能互换**。

### 3.3 idbloader（`RKNS`）：三份 loader 的 SPL 设备树都不是 AI733 自己的型号

idbloader 是 **DDR 初始化 bin + U-Boot SPL** 两段裸二进制，拼在一个 `0x8000` 处的 `RKNS` 头后面（`+0x08` 起两个 u16 = `0x0180` / `0x0002`，与「0x180 字节头表 + 2 条 hash 记录」吻合；记录各 88 B，含 32 B 的 SHA-256 样值）。`0x180`~`0x800` 全 0，`0x800` 起才是可执行的 DDR 初始化代码（首指令 `b #4`）。

**SPL 自带一棵只够 SPL 阶段 probe 的小设备树**，model 直接暴露构建时用的模板板：

| | Armbian | 厂商 Debian | **第三方 fnOS** |
|---|---|---|---|
| 偏移 / 大小 | `0x8000` / 221,184 B（尾部 2 KiB `0xFF` 烧写填充） | `0x8000` / 304,602 B（止于内嵌 dtb 末尾，其后全 0） | `0x8000` / 320,612 B（止于内嵌 dtb 末尾，其后 8,035,229 B 全 0） |
| DDR blob | `v1.20-b8ce94f14b` | 无版本标签（2017.09 老件） | **`v1.18-9fa84341ce`** |
| SPL | `2026.04_armbian-…-S88dc…` | `2017.09-g5f53abfa1e-221223 #zzz` | `2017.09_armbian-…-S3f41-Pdfdd-H967e-Ve308-Bbf55-R448a` |
| SPL dtb 相对偏移 / 大小 | `0x341A8` / 5,076 B | `0x492E8` / 4,850 B | `0x55058` / 5,132 B |
| SPL dtb `model` | **`Radxa ROCK 5 ITX`**（`radxa,rock-5-itx`） | **`Rockchip RK3588 Evaluation Board`**（`rockchip,rk3588-evb`） | **`Radxa ROCK 5 ITX`**（`radxa,rock-5-itx`） |
| 头里的串口 | `serial2 = /serial@feb50000` | 同 | 同 |
| 实机结果 | **上电串口 0 字节**（SPL 打印前即死） | 原厂出厂件，可用 | **能启动** |

**结论修正**：三份 loader 的 SPL dtb **都不是**「AI733」专属型号 —— 两个拿 ROCK 5 ITX 建，一个是 RK 官方 EVB 通用件。所以**决定能不能启动的不是 SPL dtb 的板名**：Armbian 与本件（fnOS）的 SPL dtb 板名完全相同，一个死一个活，差别在 **DDR blob 与 SPL 构建**——可用组合是 `DDR v1.18-9fa84341ce` + `U-Boot SPL 2017.09` 系，Armbian 的 `DDR v1.20` + `2026.04` 在这块板上过不了 DRAM 训练。

板级信息一律推迟到内核 dtb 才出现（第 4 节），因此 `AI733` 这个型号在 loader 层始终是「借用别人的 SPL dtb」。三份 loader **互相不能混搭**（DDR 参数、SPL probe 的设备树、BL31 载入地址都不同）。

> 补充：`fnos` 那份与 `vendor` 那份虽同属 2017.09 代，但**不是同一个构建**（SPL 版本串不同、FIT 布局不同：vendor 用 `data-position`，fnos 用 `data-offset` + external data），也不能互换。

> 两张 hash 记录因为是「拼接后整包自校验」的产物、覆盖区间无法用常见切法（整段 / 0x800 起 / 组件区间）复现，**本仓只做原样切片、不做 hash 校验**，切片边界由「内嵌 dtb 末尾」这一硬证据确定。

### 3.4 第三方 fnOS：`u-boot.itb` 是 **external data** FIT

`0x800000` 处 FIT `totalsize` 只有 **1971 B**，真数据按 `data-offset` 追加在后，且 **`data-offset` 相对 `FIT 头 + 0x800`**（不是相对 FIT 头）：

| image | offset | size | 绝对范围 | 载入地址 |
|---|---|---|---|---|
| `uboot` | `0x000000` | 1,199,592 | `0x800800..0x9255e8` | `0x200000` |
| `atf-1` | `0x124e00` | 204,860 | `0x925600..0x95763c` | `0x40000` |
| `atf-2` | `0x157000` | 36,864 | `0x957800..0x960800` | `0xff100000` |
| `atf-3` | `0x160000` | 24,576 | `0x960800..0x966800` | `0xf0000` |
| `fdt` | `0x166000` | 16,441 | `0x966800..0x96a839` | — |

基址 `+0x800` 是**用 FIT 内 `hash/value` 反证**的：换成 `FIT头` / `+0xa00` / `+0x200` 五段都算不出记录值。
`0x96a839` 之后到 16 MiB 全 `0x00`，所以 `u-boot.itb` 长度就是 1,484,857 B。
FIT 里没有 `optee` 段（厂商那份有 465,304 B 的 OP-TEE）。

### 3.5 自校验（已逐项比对通过）

切出来的每一段，SHA-256 与 FIT 内 `hash { algo = "sha256" }` 记录完全一致：

| 段 | SHA-256（前 8 字节） |
|---|---|
| armbian `u-boot.bin` | `fcff99fe5c9922a2…` |
| armbian `atf-1.bin`（BL31） | `263477798a027b2d…` |
| armbian `fdt-1.dtb` | `9caa71aeba97f419…` |
| vendor `uboot.bin` | `5a81f1a7704006fe…` |
| vendor `atf-1.bin` | `c902200be1343fe5…` |
| vendor `optee.bin` | `66e30bf9e879405a…` |
| vendor `fdt.dtb` | `8ecccd16d2f12c4f…` |
| vendor `boot-fdt.dtb` | `b439b2a6bedb1c64…` |
| **fnos `u-boot.bin`** | `9db4275c133170a0…` |
| **fnos `bl31.bin`（atf-1）** | `7612223b82b911a5…` |
| **fnos `atf-2.bin`** | `70505bb764db81a6…` |
| **fnos `atf-3.bin`** | `b2af21b50499777f…` |
| **fnos `fdt-1.dtb`** | `61f8f4cb0e6e04dd…` |

> fnos 这五条与 [`meta/boot-hang-boot-targets.md`](meta/boot-hang-boot-targets.md) 第 4 节记录的哈希逐字节相同
> —— 那份文档分析的镜像就是本仓 `fnos/` 的来源件，两边可互相引用。

三份 idbloader 没有 FIT 那样的逐段 hash 可比，整包校验和记在 `meta/SHA256SUMS`
（`armbian idbloader.img` = `ef26ba611140bf9c…`、`vendor idbloader.img` = `28a22d98ea7fa213…`、`fnos idbloader.img` = `f0492a5c2501aaf3…`）。

---

## 4. 四份设备树

| 文件 | 来源 | 大小 | 节点数 | model |
|---|---|---|---|---|
| `armbian/dts/rk3588-ai-733.dtb` | ext4 `/boot/rk3588-ai-733.dtb` | 287,001 | 1569 | `AI733 RK3588 Board` |
| `vendor/dts/boot-fdt.dtb` | `p3 boot` 的 FIT `images/fdt` | 291,494 | 1578 | `Rockchip RK3588 EVB7 LP4 V10 Board` |
| `vendor/dts/root_ai-733-original.dtb` | rootfs `/root/ai-733-original.dtb` | 291,802 | 1581 | 同上 |
| `vendor/dts/root_current.dtb` | rootfs `/root/current.dtb`（运行期 dump） | 294,912 | 1582 | 同上 + `serial-number` + `/memory` |

**关键结论：配置基准是原厂 `vendor/dts/boot-fdt.dtb`**（详见 [`meta/vendor-baseline.md`](meta/vendor-baseline.md)）。它虽然沿用 `rockchip,rk3588-evb7-lp4-v10` 的 compatible（RK 模板没改名），但补齐了全部板级定制 —— `gpio-innohi`（15 个受控点）、`mcu_s105`、双 DSI 面板、LVDS 桥、触摸、ADC 按键、红外、7 路串口、CAN；而 Armbian 那份虽然有 `ai733,rk3588` 的名字，却是第三方拿 Rock 5 ITX 套出来的**最小可用版，比原厂少 151 个板级节点**。**名字是 Armbian 的，配置是原厂的。**

> 第三方 fnOS 的板级 DTB（130,337 B，能启动本板的那份）不在本仓，归档在 `ai-ff` 仓的 `refs/rk3588-ai-733-fnos-hardware-truth.dtb` 与 `refs/fnos-boot/`。

### 4.1 主要差异（完整清单见 `meta/dts-compare.md`）

- **原厂比 Armbian 多 151 个节点**（三份原厂 dtb 分别多 151 / 154 / 155）：`gpio-innohi` 整棵子树（15 个受控点）、`mcu_s105` 板级属性、`adc-keys`（menu/back/vol±）、3 路 `pwm-backlight`、`dsi@fde20000` / `dsi@fde30000` 面板与时序、`panel-edp0`、`lcd_param` 十种屏参、`gm8775` LVDS 桥、`gt9xx` 触摸、`bt-sound` / `bt-sco` / `dp0-sound` / `dp1-sound` / `spdif-tx*-sound`、`hdmiphy@fed6/7`、PCIe 与 MIPI 各路 regulator、红外 `ir_key1`、PVTM ×5。逐组清单见 `meta/vendor-baseline.md`。
- **另有 142 个节点只在 Armbian 里**（原厂没有）：多数是命名差异而非功能差异 —— OPP 表节点名（Armbian `opp-b-1008000000` / 原厂 `opp-1008000000`）、`gpu-panthor@fb000000`（Armbian 主线 panthor）对原厂 `gpu@fb000000`、以及 Armbian 自己的 `gpio-leds` / `dmcdbg`。逐条见 `meta/dts-compare.md`。
- **面板 LED 引脚两边一致**：`LED_B = GPIO2_B6`、`LED_Y = GPIO0_C5`；差别只在驱动 —— Armbian 用标准 `gpio-leds`（`default-trigger = "default-on"` / `default-state = "off"`），厂商用私有 `gpio-innohi`（带 `default-mode` / `default-value` / `boot-value` 语义）。
- **12V 风扇两侧同源**：`pwm-fan` 都挂在 `pwm@fd8b0010`（20 kHz，周期 `0xc350`），档位 `0/50/100/150/200/255`；厂商额外带 `rockchip,temp-trips = 50000/55000/60000/65000/70000`（vendor 6.1 私有扩展，主线不认），Armbian 没写。
- **status 差异 27~30 处**（`meta/dts-compare.md` 有全表），典型如：`pwm@fd8b0030`（Armbian disabled / 厂商 okay）、`can@fea60000`、`i2c@feaa0000`、`serial@feb*`、`hdmi@fdea0000`、`spdif-tx@*`、`usbhost3_0`。

### 4.2 MCU 子系统（详见 [`mcu/README.md`](mcu/README.md)）

本板有一颗独立 MCU 掌管整机电源，挂在 **i2c4（`i2c@feac0000`，引脚 GPIO1_A3/A2）/ 地址 0x40**，`compatible = "innohi,mcu_s105"`。两侧 DTS 用的**不是同一套断电机制**：

| | 厂商 Debian | Armbian |
|---|---|---|
| 机制 | 看门狗喂狗：每 6 秒写 `/sys/devices/platform/misc_power_en/mcu` 0→1 | 关机末段 i2c 发帧 `w7@0x40 01 00 00 00 ff 00 00` |
| 触发点 | 60 秒不喂即断电（被动兜底） | `poweroff`/`halt` 时主动通知，`reboot` 不发 |
| 附带 | 打开 RTC wakeup，定时开关机 | 先 `hdparm -y` 驻停旋转盘（避免断电磁头回缩的咔哒声） |
| 板级契约 | `ir_pwr_code0..2`（NEC 红外电源码）、`wdt_timeout=60`、`wdt_auto=1` | **全部缺失** |

**Armbian 侧的脚本目前是孤儿**：`/usr/lib/systemd/system-shutdown/` 与 `/etc/systemd/system-shutdown/` 均不存在，`shutdown.target.wants` 里只有 `fake-hwclock-save.service`，`innohi` 驱动 `.ko` 也不存在 —— 映射里放了脚本却没有任何东西调用它，入手后需自行挂 hook。完整待补清单见 [`mcu/README.md`](mcu/README.md) 第四节、第五节。

---

## 5. 复现

需要 Python 3.8+（不需要 dtc、不需要 root、不需要挂载镜像）：

```bash
# Armbian 镜像（.zip 解压出的 .img）
python tools/extract.py Armbian_26.11.3_ai-733_trixie_vendor_6.1.172_minimal.img out-armbian --tag=armbian

# 厂商备份镜像（先只解出前 16 GiB）
gzip -dc ai733-debian-backup.img.gz | head -c 17179869184 > head16g.img
python tools/extract_vendor.py head16g.img out-vendor

# 想看镜像里别的板子的 dtb（Armbian 那份 ext4 里有 283 个）
python tools/extract.py <img> out2 --dtb-glob='rk3588*.dtb'

# 反编译任意 dtb / 对比多份 dtb
python tools/fdt2dts.py <dtb> > out.dts
python tools/compare_dtb.py "A:a.dtb" "B:b.dtb" > compare.md
```

拿 `dtc` 复核（可选）：

```bash
dtc -I dtb -O dts -o a.dts armbian/dts/rk3588-ai-733.dtb   # 与 armbian/dts/rk3588-ai-733.dts 应等价
dtc -I dts -O dtb -o a.dtb armbian/dts/rk3588-ai-733.dts   # 回编译（需自行补 /include/ 依赖）
```

> 说明：`fdt2dts.py` 的输出与 `dtc -I dtb -O dts` 同风格（tab 缩进、`<0x..>` 单元、字符串列表），但**不产出 phandle 符号名**，只有数字；需要语义化名字时仍建议在 Linux 侧用 `dtc`。
>
> `idbloader.img` 曾被 `.gitignore` 的 `*.img` 规则挡在库外（整盘镜像不该入库，loader 该入），
> 现在 `.gitignore` 里加了 `!*/u-boot/idbloader.img` 例外，提取件直接 `git add` 即可，不必 `-f`。

---

## 6. 校验

```bash
sha256sum -c meta/SHA256SUMS
```

## 7. 已知限制

- 厂商镜像的 `userdata`（104 GiB）等尾部区域未解压；`root_current.dtb` 是运行期 dump，`/memory` 与 `serial-number` 由 U-Boot 注入，不是 DTS 源文件内容。
- `boot.cmd` / `boot.scr` 是编译前/后的同一份脚本，`.scr` 为 U-Boot 可执行的 FIT 包装。
- Armbian ext4 里另有 283 个其它板子的 dtb（`/boot/dtb-6.1.172-vendor-rk35xx/rockchip/`），本仓只取了本板的；需要别的可用 `--dtb-glob` 自己捞。
- 厂商 `U-Boot 2017.09` 与 Armbian `2026.04` 的载荷布局、载入地址都不同，**切勿混用**。
- `fnos/u-boot/loader-16m.bin` 是**未打补丁的原件**：默认 `boot_targets` 把 eMMC 排第六，冷启动会停在 nvme 探测（见 [`meta/boot-hang-boot-targets.md`](meta/boot-hang-boot-targets.md)）。要能用需改 env 串与 FIT 内 uboot 哈希两个扇区；本仓保留原件作对照基线。
- `fnos` 只取 loader（前 16 MiB），p1 根分区未提取。
- **MCU 脚本未接线**：Armbian 映像里 `ai733-mcu-poweroff.sh` 没有 systemd-shutdown hook 挂载点，
  原厂 `mcu.service` 在 `multi-user.target.wants` 里也无 enable 链接 —— 两者都需要实机
  `systemctl` 确认后再启用，不要凭文件存在判断已生效。
- 厂商 `mcuDaemon.sh` 是死循环喂狗脚本，**不要直接搬进 Armbian**：缺 `misc_power_en` 驱动时会一直刷错，
  行为不符时还可能触发意外断电。

---

## 8. 原厂 Android 12 导出镜像（`android/`，后增）

来源：原厂 RKDevTool 导出的 `ExportImage.img` → 重命名 `AI-733_Android_full_no_userdata_20261226.img`
（5,515,509,760 B，SHA-256 `ab0ff7796911f93b48314f79641e9d6897a06086ed36942e0b0d2cb0900800fe`）。
含保护性 MBR + GPT + 分区 1–16，**userdata 分区（起始 LBA `0xA46000`）未导出**，镜像本体不入库。
本目录只存**提取产物**（含反编译 DTS、U-Boot/FIT 切段、boot/recovery 头、各分区文件清单、关键配置与提取脚本），完整硬件事实见：

- [`android/HARDWARE-FACTS.md`](android/HARDWARE-FACTS.md)（548 行，按“固件身份 / 引导链 / GPT / boot-recovery / super / DTB / 电源 / 显示 / 音频 / 摄像头 / 无线 / 热管理 / M.2-NVMe”组织）
- [`android/README.md`](android/README.md)（目录索引）

关键结论（均取自镜像字节）：

| 项 | 事实 |
|---|---|
| 平台 | RK3588（`rockchip,rk3588-evb7-lp4-v10`，产品 `rk3588_t`，`persist.ynh.product=YNH-RK3588`，Android 12 / SDK 32，内核 5.10.160，`userdebug` + permissive） |
| 引导链 | `idbloader.img`（302,554 B，5 份槽位同内容）+ `u-boot.itb`（2,282,445 B FIT：U-Boot 2017.09 + ATF v2.3-589 + OP-TEE 3.13.0，各段 SHA-256 与 FIT hash 节点逐项一致）+ `dtbo`（reboot-mode 覆盖层 379 B） |
| 板级 DTB | 出厂主 DTB `ynh733`（1,539 节点）；RSCE 中 `rk-kernel.dtb` 与 `ynh732.dtb` 内容相同（均为通用 EVB7 改），真正 ynh732 专用 DTB 只在 boot/recovery 追加 blob 里；三份 DTB 及 diff 见 `android/dts/` |
| 分区 | 17 项 GPT：`security/uboot/trust/misc/dtbo/vbmeta/boot/recovery/private/private1/backup/cache/metadata/baseparameter/super/private2/userdata(未导出)`；`super` 为 4 GiB LP v10 动态分区（system/system_ext/vendor/vendor_dlkm/odm/odm_dlkm/product 共 7 个） |
| 电源 | RK806（SPI2，`interrupts=<7 8>` → GPIO0_A7）21 路 + 2×RK8602/RK8603（A76 大核/NPU 调压）+ 固定稳压；`gpio-innohi` 13 个板级控制点（含 `usb20_host_pwren1/2`、`usb30_host_pwren`、`ext_12V/5V/3V3`、`vbyone_reset`） |
| WiFi/BT | WiFi 标称 `ap6398s`（SDIO `mmc@fe2d0000`，`sdio-pwrseq` GPIO4_C2，唤醒 GPIO0_B2；驱动 `bcmdhd.ko` 3,065,608 B + `dhd_static_buf.ko`）；BT UART9 `/dev/ttyS9`（GPIO2_C1 复位、GPIO4_C6 唤醒、GPIO0_A0 中断）；`aic8800_*` 为备用套件（`vendor_dlkm` 共 8 个 .ko） |
| 显示 | `dsi@fde20000/30000`（+GM8775 LVDS 桥）、`hdmi@fde80000/fdea0000`、`dp@fde60000`、HDMI IN；屏参以 `private` 分区文本与 `vendor/etc/lcd_param_rk3588.txt` 为准（两处 `lcd0_type` 不一致：private=3，txt=2，已如实并列），`lcd_density=160` |
| 音频/摄像头 | ES8388（I²C7 0x11）+ I²S-TDM；仅 ynh733 启用 GC2053（0x37，GPIO1_B0 复位）/GC2093（0x7E，GPIO1_A7 复位）双摄链路（rkisp×2 + rkcif + D-PHY） |
| 其它 | 触摸 GT9xx（I²C2 0x14，复位 GPIO0_C6 / 中断 GPIO0_D3）、RTC PCF8563（I²C6，供 WiFi/BT/SDIO 外部时钟）、MCU S105（I²C4 0x40，看门狗 60 s、红外编码）、PCIe Gen2 ×2 + SATA（combphy0/1/2）、RTL8168 千兆（`r8168.ko` ×2，GMAC 全 disabled） |
| M.2 / NVMe | PCIe 3.0 x4（`pcie@fe150000` + `phy@fee80000` + `vcc3v3_pcie30`，复位 GPIO4_B6、3.3 V 使能 GPIO3_A4）；ynh733 默认 disabled、ynh732 okay（但 ynh732 禁双摄）；内核已内置 NVMe/PCIe3 驱动；U-Boot 带 `_m.2` 板名动态启用逻辑；镜像无实际 NVMe 盘数据；详见 `android/HARDWARE-FACTS.md` §17 与 `android/dts/m2-nvme-enable.patch` |

> 与前面 `armbian/`、`vendor/`、`fnos/` 三线的关系：同一 AI733 硬件，Android 出厂镜像的 DTB 名、分区布局、电源/GPIO/显示配置与 Debian 线**不完全相同**，按各自镜像字节为准，不要交叉套用。
