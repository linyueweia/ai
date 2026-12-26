# AI-733 原厂 Android 12 固件 —— 硬件全部事实（提取总表）

> 来源：`AI-733_Android_full_no_userdata_20261226.img`（原厂出厂 Android 导出镜像，5,515,509,760 B = 0xA46000 扇区，不含 userdata 数据）。
> 本文所有条目均来自镜像内字节（DTB/DTS、分区、ext4 配置、FIT/AVB/Boot 头），不引用任何外部资料。
> 机器可读版：`raw/facts_ynh733.json` 不随仓；同内容见 `dts/ynh733.dts` 与 `rootfs/` 下原文件。

## 0. 固件身份

| 项 | 值 | 出处 |
|---|---|---|
| 镜像 SHA-256 | `ab0ff7796911f93b48314f79641e9d6897a06086ed36942e0b0d2cb0900800fe` | 整文件 5,515,509,760 B |
| 板型/型号 | `YNH-RK3588`（`persist.ynh.product`）；产品名 `rk3588_t`，board `rk30sdk`，平台 `rk3588`，SoC `RK3588` | vendor/build.prop |
| 板级 DTB 型号 | `ynh733`（`/private` 文本 `board@ynh733:...`；`lcd_param_rk3588.txt` 同）；DTB 列表含 `ynh732/ynh732_m.2/ynh733/ynh733_m.2` | private、vendor/build.prop `ro.innohi.dts0..3` |
| Android 版本 | 12 (SDK 32)，`SQ3A.220705.003.A1`，build `zql.20240617.164558`，`userdebug` + `release-keys`，安全补丁 `2022-07-05` | 各 build.prop |
| 构建信息 | `Mon Jun 17 16:45:55 CST 2024`，user `zql`，host `246`，fingerprint `rockchip/rk3588_t/rk3588_t:12/SQ3A.220705.003.A1/zql06171645:userdebug/release-keys` | build.prop |
| SDK 标识 | `ro.vendor.sdkversion=rk3588_ANDROID12.0_MID_V1.0`，`ro.rksdk.version=ANDROID12_RKR14` | vendor/build.prop |
| 内核 | **5.10.160**（`zql@246`，Linaro GCC 6.3.1 20170404，`#181 SMP PREEMPT Mon Jun 17 16:45:23 CST 2024`）boot/recovery 同一内核 | boot/recovery kernel |
| 安全状态 | cmdline `androidboot.selinux=permissive`、`buildvariant=userdebug`；vbmeta 头 `alg=0`（NONE）、`auth_size=0`、`flags=2`（verity disabled）| boot header、vbmeta |
| 分区表 | GPT 17 项（见 `gpt.json` / `gpt.txt`），导出至 LBA 0xA45FFF，userdata 仅占 GPT 表项（起始 LBA 0xA46000）**未导出** | GPT |

## 1. 引导链与 U-Boot

| 阶段 | 镜像内位置 | 产物 | 字节 | SHA-256 |
|---|---|---|---|---|
| 一级 loader (DDR init + SPL) | 偏移 `0x8000`（GPT 之前），重复 5 份槽位，取 slot0 | `u-boot/idbloader.img`（`u-boot/idbloader-slot0-512KiB.bin` 为整槽位） | 302,554 | `6e9763b4ef807aad9781ce006265002f26149cce7eeca9afcf0ac149de9f62e6` |
| ↳ 内嵌 SPL DTB | idbloader 内 `0x48ae8` | `u-boot/idbloader-spl.dtb/.dts`（model `Rockchip RK3588 Evaluation Board`，4850 B，`d00dfeed`） | 4,850 | `969e79106b73205564a90b55e744cf195244d4559389a4867be6cb19c7ca097d` |
| U-Boot FIT | uboot 分区（LBA 0x4000） | `u-boot/u-boot.itb` | 2,282,445 | `a8ed2c34c7553677951d5e8b1d8e2db02cdc21d616841ee38913e4966105927c` |
| 板级配置 DTB | `dtbo` 分区（LBA 0xA000） | `dtbo/overlay-0.dtb/.dts`（overlay: `reboot-mode` → `mode-bootloader/charge/fastboot/loader/normal/recovery`） | 379 | `4860834fec748f221c35d585edd5554736dc6178aeb681b4560a2b132a5964da` |

**idbloader 细节**：槽位 512 KiB = `RKNS` 头(42 B 有效) + DDR init + U-Boot SPL + 内嵌 SPL DTB(4,850 B)，有效数据止于内嵌 DTB 末尾（偏移 `0x49DDA` = 302,554 B）；紧随其后到 `0x4A5D8` 还有 2,047 B 非零数据（另一份 DTB 的字符串表残片，如 `sdmmc-*`、`crypto@fe370000`、`u-boot,spl-boot-order`），属槽位残留，非 SPL 镜像内容；`gpt` 之前 `0x8000/0x88000/0x108000/0x188000/0x208000` 5 个槽位各存一份相同的 302,554 B idbloader。

**uboot 分区 FIT**（`u-boot/fit-structure.dts`，FIT 头 `totalsize=0x22D800`，时间戳 `0x666FF78A` = 2024-06-17，description `FIT Image with ATF/OP-TEE/U-Boot/MCU`）：

| FIT image | data-position | data-size | load | 内容/版本（镜像内字符串） | SHA-256（已与 FIT hash 节点逐项比对一致） |
|---|---|---|---|---|---|
| `uboot` | `0x1000` | `0x17cfb8` | `0x200000` | U-Boot 2017.09 (Jun 17 2024 - 16:44:55 +0800) | `da20d3f9a54d75d20f2495d9c8acac60d19321997d04b4eee187416ff7ca245e` |
| `atf-1` | `0x17e000` | `0x3084c` | `0x40000` | ARM Trusted Firmware `v2.3():v2.3-589-g3389cfdda:derrick.huang` | `7efcd01a0f48d453cff136f53270148e2d9f1f4cb420c8ad9c05a8715f71c1bd` |
| `atf-2` | `0x1aea00` | `0x6000` | `0xf0000` | ARM Trusted Firmware（辅助段） | `da90adf3a40a0525ec651d1163423aac8e624b87da98537dc44aa9b948e9affb` |
| `atf-3` | `0x1b4a00` | `0x6000` | `0xff100000` | ARM Trusted Firmware（辅助段） | `1163474a5bd83dafac287a91c63f5dc11b9ea4c9178af5b744c3ed5e49958783` |
| `optee` | `0x1baa00` | `0x70998` | `0x8400000` | OP-TEE `U3.13.0-698-g7f1ea6d6e #hisping.lin (gcc 10.2.1) #53 Wed Apr 19 14:30:2x` | `6193f4aac71fe1cf53b026871da43700c0f828a0b1825c91ac765ff710330649` |
| `fdt` | `0x22b400` | `0x1fcd` | `(控制 DTB)` | model `Rockchip RK3588 Evaluation Board` | `8ecccd16d2f12c4f5639c386e51f206eb679638495283d9297497ddfb0aae01a` |

FIT `configurations.conf`：`description="rk3588-evb"`，`firmware="atf-1"`，`loadables="uboot atf-2 atf-3 optee"`，`fdt="fdt"`（含 `signature` 子节点，无公钥）。

## 2. GPT 分区表与各分区实际内容

| # | 分区 | 起始 LBA | 结束 LBA | 大小 | 实际内容（扫描镜像） |
|---|---|---|---|---|---|
| 1 | `security` | 8192 (`0x2000`) | 16383 | 4.00 MiB | `SSKR` 头（v2, 0x55）+ 加密段（非零仅 0x0..0x100000 内 141,200 B，58 个 4K 块） |
| 2 | `uboot` | 16384 (`0x4000`) | 24575 | 4.00 MiB | FIT 镜像 2,282,445 B（见 §1） |
| 3 | `trust` | 24576 (`0x6000`) | 32767 | 4.00 MiB | 仅 `0x801..0x9F8`（2049..2552）504 B 的 `AB0` 结构体（与 misc 同位置字节完全相同），其余全 0 |
| 4 | `misc` | 32768 (`0x8000`) | 40959 | 4.00 MiB | `0x4000`: Android BCB `boot-recovery` + `--wipe_all`；`0x801`: 同上 504 B `AB0` 块；`0xC000..4MB`: ~3.9 MB 残留数据（RK3588 DTB 字符串 + ARM64 代码，含 `suspend/bus/utmi/php/pipe`、`usb@fcd00000` 等） |
| 5 | `dtbo` | 40960 (`0xA000`) | 49151 | 4.00 MiB | DTBO overlay-0（`d7b7ab1e`，1 entry，379 B，见 §1） |
| 6 | `vbmeta` | 49152 (`0xC000`) | 51199 | 1.00 MiB | `AVB0` v1.0：`required_libavb=1.0`，`auth=0`，`aux=0`，`alg=NONE(0)`，`flags=2`，`rollback_index=0`，无描述符/签名 |
| 7 | `boot` | 51200 (`0xC800`) | 153599 | 50.00 MiB | Android boot v2（见 §3）kernel 38,993,928 B + ramdisk 1,351,140 B + second(RSCE) 953,856 B + 追加 DTB blob 838,586 B |
| 8 | `recovery` | 153600 (`0x25800`) | 374783 | 108.00 MiB | Android boot v2：同一 kernel + ramdisk 35,793,718 B + second(RSCE) 953,856 B + recovery_dtbo 443 B(`0x483D040`) + 追加 DTB blob 838,586 B(`0x483D800`) |
| 9 | `private` | 374784 (`0x5B800`) | 382975 | 4.00 MiB | 文本：`board@ynh733:lcd0_type@3:lcd1_type@2:lcd2_type@0:lcd0_clk@148:lcd0_x@1920:lcd0_y@1080:...`（1920×1080 屏参、背光 10..255、`mipi_lcd_index@0`、`default_volume@100`、`max_volume@140`、`lcd_density@160`，整分区 4 MiB 以 0 结束） |
| 10 | `private1` | 382976 (`0x5D800`) | 587775 | 100.00 MiB | ext4（1024 块，100 MiB，inode 25,688，无 label），出厂空盘（仅 0x40000 起少量元数据） |
| 11 | `backup` | 587776 (`0x8F800`) | 1349631 | 372.00 MiB | 全 0（390,070,272 B） |
| 12 | `cache` | 1349632 (`0x149800`) | 2136063 | 384.00 MiB | ext4（4096 块，384 MiB，98,304 inode，无 label），出厂空盘（仅 ~4 MB 元数据） |
| 13 | `metadata` | 2136064 (`0x209800`) | 2168831 | 16.00 MiB | ext4（4096 块，16 MiB，4,096 inode）：`/metadata/{lost+found,password_slots,bootstat,userspacereboot,watchdog,staged-install,vselinux,sehash,selinux}`（加密/启动元数据） |
| 14 | `baseparameter` | 2168832 (`0x211800`) | 2170879 | 1.00 MiB | `BASP` v2：11 条 `DISP_0..DISP_10` 显示参数记录（非零 829,096 B），RK 显示参数区 |
| 15 | `super` | 2170880 (`0x212000`) | 10559487 | 4096.00 MiB | Android dynamic partitions（LP metadata v10.0，2 slot，见 §4） |
| 16 | `private2` | 10559488 (`0xA12000`) | 10772479 | 104.00 MiB | 仅 22 B：`innohi_private_rawdata`（其余全 0，109,051,904 B） |
| 17 | `userdata` | 10772480 (`0xA46000`) | 122126271 | 54371.97 MiB | **未导出**（GPT 中起始 LBA 0xA46000，镜像到 0xA45FFF 结束） |

> 导出镜像大小 5,515,509,760 B：LBA 0..0x4000 为保护性 MBR+GPT 头+`0x8000` 起的 5 份 idbloader 槽位（`0x8000` 之前为 RKNS loader 区）；`0x4000` 起为各分区数据；末尾 `0xA45FFF`。

## 3. boot / recovery（Android boot image v2）

| 字段 | boot | recovery |
|---|---|---|
| magic | ANDROID! | ANDROID! |
| header_version | 2 | 2 |
| header_size | 1660 | 1660 |
| page_size | 2048 | 2048 |
| os_version | 0x18000167 | 0x18000167 |
| os_patch | 12-00 | 12-00 |
| kernel_size | 38993928 | 38993928 |
| kernel_addr | 0x10008000 | 0x10008000 |
| ramdisk_size | 1351140 | 35793718 |
| ramdisk_addr | 0x11000000 | 0x11000000 |
| second_size | 953856 | 953856 |
| second_addr | 0x10f00000 | 0x10f00000 |
| tags_addr | 0x10000100 | 0x10000100 |
| dtb_size | 838586 | 838586 |
| dtb_addr | 0x11f00000 | 0x11f00000 |
| recovery_dtbo_size | 0 | 443 |
| recovery_dtbo_offset | 0 | 75747328 |
| kernel_sha256 | 39df122b69060c410fc455609bb6cf43e0d3d33ea1ce6786ee74686bf2e73b56 | 39df122b69060c410fc455609bb6cf43e0d3d33ea1ce6786ee74686bf2e73b56 |
| ramdisk_sha256 | 965131682cbe8d7270ceed51ee773da7dfdbc59aad3bdc4ec7d9d53f724e22c4 | 34c19e906067ee27e144b98bd4380ae380ebe8083949bc9523cd055633ea8902 |
| ramdisk_files | 13 | 653 |

- **cmdline（两者相同）**：`console=ttyFIQ0 firmware_class.path=/vendor/etc/firmware init=/init rootwait ro loop.max_part=7 androidboot.console=ttyFIQ0 androidboot.wificountrycode=CN androidboot.hardware=rk30board androidboot.boot_devices=fe2e0000.mmc androidboot.selinux=permissive buildvariant=userdebug`
- **内核版本串（两者同一内核）**：`Linux version 5.10.160 (zql@246) (aarch64-linux-gnu-gcc (Linaro GCC 6.3-2017.05) 6.3.1 20170404, GNU ld (Linaro_Binutils-2017.05) 2.27.0.20161019) #181 SMP PREEMPT Mon Jun 17 16:45:23 CST 2024`
- **boot ramdisk**（gzip，13 条 cpio 项）：`debug_ramdisk/ dev/ fstab.rk30board init(2.93 MB) metadata/ mnt/ proc/ second_stage_resources/ sys/ system/etc/ramdisk/build.prop` —— 仅 first-stage init + `fstab.rk30board` + `system/etc/ramdisk/build.prop`（清单 `boot/boot-ramdisk-files.txt`）。
- **recovery ramdisk**：gzip，653 项（完整 recovery 根 `/bin /etc /sbin /system /vendor /odm /product …`，含 `init.recovery.rk30board.rc`），清单 `boot/recovery-ramdisk-files.txt`。

**RSCE 资源（second 段，953,856 B，`RSCE` v1.1.1，5 项，表项 0x200 步进，offset 以 512B 扇区计）**：
| # | 名称 | 类型 | 文件偏移 | 大小 | 实际内容 |
|---|---|---|---|---|---|
| 0 | `ENTRrk-kernel.dtb` | 20 (0x14) | `0xC00` | 281092 | FDT totalsize=281092, sha256 `af975e20f6978a2f`, model `Rockchip RK3588 EVB7 LP4 V10 Board`, compatible `rockchip,rk3588-evb7-lp4-v10 rockchip,rk3588` |
| 1 | `ENTRynh732.dtb` | 20 (0x14) | `0x45800` | 281092 | FDT totalsize=281092, sha256 `af975e20f6978a2f`, model `Rockchip RK3588 EVB7 LP4 V10 Board`, compatible `rockchip,rk3588-evb7-lp4-v10 rockchip,rk3588` |
| 2 | `ENTRynh733.dtb` | 20 (0x14) | `0x8A400` | 280980 | FDT totalsize=280980, sha256 `0bef205fc7e1d239`, model `Rockchip RK3588 EVB7 LP4 V10 Board`, compatible `rockchip,rk3588-evb7-lp4-v10 rockchip,rk3588` |
| 3 | `ENTRlogo_kernel.bmp` | 20 (0x14) | `0xCEE00` | 52814 | BMP 232x223 8bpp sha256 `ffd2434dbc22b227` |
| 4 | `ENTRlogo.bmp` | 20 (0x14) | `0xDBE00` | 52814 | BMP 232x223 8bpp sha256 `ffd2434dbc22b227` |

> ⚠ 事实校正：RSCE 中 `rk-kernel.dtb` 与 `ynh732.dtb` 两项内容**完全相同**（都是 281,092 B 的 `af975e20…` 通用 EVB7 DTB），真正不同的 ynh732 专用 DTB（276,514 B `4d3b0b81…`）只存在于 boot/recovery 末尾追加的 DTB blob 中。

**boot/recovery 末尾追加 DTB blob（`dtb_size=838,586`）** = 三份 DTB 按顺序直接拼接：
| 顺序 | 偏移(boot) | 大小 | SHA-256 | 文件 |
|---|---|---|---|---|
| 1 | `0x2764000` | 276514 | `4d3b0b81d60206d5…` | ynh732 专用（含 GPIO4、启用 PCIe fe150000、禁用摄像头链） |
| 2 | `0x27A7822` | 281092 | `af975e20f6978a2f…` | rk-kernel / 通用 EVB7（= RSCE rk-kernel.dtb = RSCE ynh732.dtb） |
| 3 | `0x27EC226` | 280980 | `0bef205fc7e1d239…` | ynh733 专用（含双摄 GC2053/GC2093、eDP1、VBYONE 复位、USB 标签） |

recovery 在 second 之后、DTB blob 之前还有 `recovery_dtbo`（443 B，`0x483D040`，DTBO 格式，内容同 dtbo 分区 overlay-0）。

## 4. super 动态分区（LP metadata v10.0）

super 分区位于 LBA 0x212000（偏移 0x42400000，4 GiB）：
- geometry（super+4096）：magic `0x616c4467`（`gDla`），结构 52 B，`max_size=65536`(扇区数上限 64 MiB 块)，`slots=2`，`block_size=4096`；
- LP metadata header（super+0x3000）：magic `0x414c5030`（`0PLA`），版本 10.0，`hdr_size=128`，`tables_size=692`；
- 块设备 `super`：`first_logical_sector=2048`，`size=4,294,967,296`；组 1 `rockchip_dynamic_partitions` `max_size=4,290,772,992`；
- 7 个逻辑分区（attr=1 READONLY，group=1，均单 extent，ext4，只读挂载，**无 userdata/空位**）：

| 逻辑分区 | 扇区数 | 大小 (MiB) | super 内扇区偏移 | super 内字节偏移 | ext4 文件数 | 内容摘要 |
|---|---|---|---|---|---|---|
| `system` | 2024936 | 988.7 | 2048 | `0x100000` | 3042 | Android 框架/Framework/APEX/字体/应用 + `system/build.prop`、`/system/etc/*` |
| `system_ext` | 316408 | 154.5 | 2027520 | `0x3DE00000` | 67 | SystemUI/Settings/Launcher/Google 框架等 system_ext 应用与库 |
| `vendor` | 604008 | 294.9 | 2344960 | `0x47900000` | 1478 | Rockchip/Innohi 板级配置、HAL 库、固件 291 个文件、摄像头 profile、`vendor/build.prop` |
| `vendor_dlkm` | 13392 | 6.5 | 2949120 | `0x5A000000` | 16 | 8 个内核模块（bcmdhd/r8168/goodix/aic8800）+ modules.* |
| `odm` | 645072 | 315.0 | 2963456 | `0x5A700000` | 50 | Google 应用与 odm 配置（`odm/etc/build.prop`） |
| `odm_dlkm` | 512 | 0.2 | 3608576 | `0x6E200000` | 4 | 仅 NOTICE.xml.gz + fs_config + build.prop |
| `product` | 2225296 | 1086.6 | 3610624 | `0x6E300000` | 370 | Google 应用、媒体音频（224 个 ogg）、overlay、`product/etc/build.prop` |

完整文件清单（5,027 行）在 `filelists/<分区>-files.txt`。

## 5. 设备树（3 份）与差异

| 文件 | SHA-256 | 大小 | 节点数 | 说明 |
|---|---|---|---|---|
| `dts/ynh733.dtb/.dts` | `0bef205fc7e1d239…` | 280,980 | 1,539 | **ynh733 板级 DTB（本机基准）**，含双摄/ISP/eDP1/VBYONE 复位 |
| `dts/ynh732.dtb/.dts` | `4d3b0b81d60206d5…` | 276,514 | 1,496 | ynh732 专用（仅存于 boot/recovery 追加 blob） |
| `dts/rk-kernel-evb7.dtb/.dts` | `af975e20f6978a2f…` | 281,092 | 1,540 | 通用 EVB7（= RSCE rk-kernel.dtb / ynh732.dtb） |

所有 DTB 的 `model` 均为 `Rockchip RK3588 EVB7 LP4 V10 Board`，`compatible = rockchip,rk3588-evb7-lp4-v10, rockchip,rk3588`（RK 模板名，板级定制在节点里）。

**ynh733 ↔ ynh732 语义差异**（忽略 phandle 重编号，完整原始 diff 见 `dts/dtb-diff.md`）：
- ynh733 独有 44 个节点：`i2c@feab0000/gc2053@37`、`gc2093@7e` 及 port/endpoint；`csi2-dphy1/2` ports；`mipi2-csi2@fdd30000`、`mipi3-csi2@fdd40000` ports；`rkcif-mipi-lvds2/3(-sditf)` port；`rkisp0-vir2`、`rkisp1-vir0` port；`panel-edp1`(+timing/port)；`gpio-innohi/vbyone_reset`。
- ynh732 独有：`gpio-innohi/GPIO4`。
- 状态差异：ynh733 中 `i2c@feab0000`、`csi2-dphy0-hw@fedc0000`、`csi2-dphy1/2`、`mipi2/3-csi2`、`rkcif*`、`rkisp@fdcb0000/fdcc0000`、`iommu@fdcb7f00/fdcc7f00/fdce0800` = `okay`；ynh732 中这些全部 `disabled`，但 `pcie@fe150000` + `phy@fee80000` = `okay`（ynh733 为 `disabled`）。
- 标签差异：ynh733 把 `gpio-innohi/usb20_host_pwren1/2`、`usb30_host_pwren` 的 `label` 设为 `USB_1/USB_2/USB_3`，ynh732 用节点名本身。

**rk-kernel（通用 EVB7） ↔ ynh733**：仅多 `gpio-innohi/GPIO4`，且 `serial@feb90000`（UART6）状态 `disabled`（ynh733 为 `okay`），其余 1,538 节点一致。

## 6. SoC / 算力 / 存储 / 外设控制器（ynh733 DTB）

- **SoC**：Rockchip RK3588（`compatible` 根含 `rockchip,rk3588`，`/soc` 内 8 核 CPU：4×Cortex-A76（cluster1/2，OPP 至 2.4 GHz）+ 4×Cortex-A55（cluster0，OPP 至 1.8 GHz），`ro.bionic.cpu_variant=cortex-a76`）。
- **GPU**：Mali-G610（`bifrost_kbase.ko` 驱动名 + `ro.opengles.version=196610` = OpenGL ES 3.2，`ro.hardware.egl=mali`，`vendor/lib64/hw/vulkan.rk3588.so`，`ro.zygote=zygote64_32`）。
- **NPU**：`rknpu`（`rknpu.ko`/`rknpu-clang.ko` 加载项；`npu-opp-table` 8 档至 1.0 GHz；`vdd_npu_s0` 由 RK8602 供电；`rockchip.hardware.neuralnetworks@1.0` HAL）。
- **VPU**：`rkvenc-core@fdbd0000/fdbe0000`、`rkvdec-core@fdc38000/fdc48000`、`jpege-core@fdba0000..`（aliases 中列出；`venc-opp-table` 800 MHz，`vdd_vdenc_s0` 由 RK806 DCDC_REG4 供电）。
- **内存**：DTB 无 `/memory` 节点（由 U-Boot 运行期填），`reserved-memory` 有 `cma`（0x10000000 起 128 MiB, reusable）、`ramoops@110000`（0x110000, 0xE0000）、`drm-logo`/`drm-cubic-lut`/`vendor-storage-rm`（0 尺寸占位）。
- **eMMC**：`mmc@fe2e0000`（`rockchip,rk3588-dwcmshc`，`bus-width=8`，`mmc-hs400-1_8v` + `mmc-hs400-enhanced-strobe`，`max-frequency=200 MHz`，`non-removable`，`full-pwr-cycle-in-suspend`）；Android `androidboot.boot_devices=fe2e0000.mmc`。
- **SD 卡**：`mmc@fe2c0000`（`rockchip,rk3588-dw-mshc`，4 bit，`sd-uhs-sdr104`，`max-frequency=150 MHz`，`no-sdio,no-mmc`，`vqmmc/vmmc` 由 `PLDO_REG5`(1.8/3.3V) 与 `vcc_3v3_sd_s0` 供电；fstab 挂 `/devices/platform/fe2c0000.mmc/…`）。
- **SDIO (WiFi)**：`mmc@fe2d0000`（4 bit，`sd-uhs-sdr104`，`non-removable`，`mmc-pwrseq=<sdio-pwrseq>`，`keep-power-in-suspend`，`cap-sdio-irq`，`max-frequency=150 MHz`）。
- **SATA**：`sata@fe210000`（`rockchip,rk-ahci`，`phys=<combphy0_ps(phy@fee00000) 1>`，**okay**）；`sata@fe230000` disabled。
- **PCIe**：`pcie@fe170000`（Gen2 `max-link-speed=2`，1 lane，`phys=<combphy1_ps(phy@fee10000) 2>`，**okay**）、`pcie@fe180000`（Gen2，1 lane，`phys=<combphy2_psu(phy@fee20000) 2>`，**okay**），二者供电 `pcie20-avdd0v85/1v8`；`pcie@fe150000`（Gen3 x4，`phys=<pcie30phy(phy@fee80000)>`，ynh733 **disabled**，ynh732 **okay**，供电 `pcie30-avdd0v75/1v8` + `vcc3v3-pcie30` 开关 GPIO3_A4）；`pcie@fe160000`、`pcie@fe190000` disabled（M.2 插槽节点与启用条件见 §17）。
- **USB**：`usbdrd3_0`（`usb@fc000000` dwc3，USB3 OTG0，`usbdp0` phy@fed80000）、`usbdrd3_1`（`usb@fc400000` dwc3，`usbdp1` phy@fed90000）、`usbhost3_0`（`usb@fcd00000` dwc3）、EHCI/OHCI 两对 `usb@fc800000/fc840000`、`usb@fc880000/fc8c0000`，USB2 PHY 4 个（`syscon@fd5d0000/…8000/…c000` + `…4000`）；供电 `vcc5v0_usbdcin→vcc5v0_usb→vcc5v0_host` 及 `gpio-innohi` 的 `usb20_host_pwren1/2`、`usb30_host_pwren`。
- **以太网**：SoC 内置 GMAC `ethernet@fe1b0000`、`ethernet@fe1c0000` 均 **disabled**；Android 通过 PCIe RTL8168（`vendor_dlkm` 的 `r8168.ko` + `r8168_1.ko`，各 641,448 B）扩展有线网卡（`ro.rk.ethernet_settings=true`）。
- **CAN**：`can@fea50000` disabled、`can@fea60000` **okay**、`can@fea70000` disabled（`rockchip,can-2.0`）。
- **UART**：10 个 `serial@*` 节点，9 个 okay（仅 `serial@feb50000`=UART2 为 disabled，但它是 bootargs `earlycon=uart8250,mmio32,0xfeb50000`；`serial@feb90000`=UART6 为 okay，`serial@febc0000`=UART9 即蓝牙 `/dev/ttyS9`）；aliases `serial0..9` 见下。

### 6.1 I²C / SPI / UART 总线

| 总线 | 地址 | 状态 | 挂载器件（compatible / 7bit 地址） |
|---|---|---|---|
| `i2c@fd880000` | `rockchip,rk3588-i2c` | okay | rk8602@42 `rockchip,rk8602`@0x42；rk8603@43 `rockchip,rk8603`@0x43 |
| `i2c@fea90000` | `rockchip,rk3588-i2c` | okay | rk8602@42 `rockchip,rk8602`@0x42 |
| `i2c@feaa0000` | `rockchip,rk3588-i2c` | okay | gt9xx@14 `goodix,gt9xx`@0x14 |
| `i2c@feab0000` | `rockchip,rk3588-i2c` | okay | gc2053@37 `galaxycore,gc2053`@0x37；gc2093@7e `galaxycore,gc2093`@0x7e |
| `i2c@feac0000` | `rockchip,rk3588-i2c` | okay | mcu_s105@40 `innohi,mcu_s105`@0x40 |
| `i2c@fead0000` | `rockchip,rk3588-i2c` | disabled | — |
| `i2c@fec80000` | `rockchip,rk3588-i2c` | okay | pcf8563@51 `nxp,pcf8563`@0x51 |
| `i2c@fec90000` | `rockchip,rk3588-i2c` | okay | es8388@11 `everest,es8388 everest,es8323`@0x11 |
| `i2c@feca0000` | `rockchip,rk3588-i2c` | okay | gm8775@2c `gm8775`@0x2c |
| `spi@fe2b0000` | `rockchip,sfc` | disabled | — |
| `spi@feb00000` | `rockchip,rk3066-spi` | disabled | — |
| `spi@feb10000` | `rockchip,rk3066-spi` | disabled | — |
| `spi@feb20000` | `rockchip,rk3066-spi` | okay | rk806single@0 `rockchip,rk806`@0x00 |
| `spi@feb30000` | `rockchip,rk3066-spi` | disabled | — |
| `spi@fecb0000` | `rockchip,rk3066-spi` | disabled | — |
| `serial@fd890000` | `rockchip,rk3588-uart` | okay | — |
| `serial@feb40000` | `rockchip,rk3588-uart` | okay | — |
| `serial@feb50000` | `rockchip,rk3588-uart` | disabled | — |
| `serial@feb60000` | `rockchip,rk3588-uart` | okay | — |
| `serial@feb70000` | `rockchip,rk3588-uart` | okay | — |
| `serial@feb80000` | `rockchip,rk3588-uart` | okay | — |
| `serial@feb90000` | `rockchip,rk3588-uart` | okay | — |
| `serial@feba0000` | `rockchip,rk3588-uart` | okay | — |
| `serial@febb0000` | `rockchip,rk3588-uart` | okay | — |
| `serial@febc0000` | `rockchip,rk3588-uart` | okay | — |

GPIO 控制器（`gpio-controller`，2 cells：pin + flags）：
- `pinctrl/gpio@fd8a0000` = **GPIO0**（`rockchip,gpio-bank`，`#gpio-cells=2`）
- `pinctrl/gpio@fec20000` = **GPIO1**（`rockchip,gpio-bank`，`#gpio-cells=2`）
- `pinctrl/gpio@fec30000` = **GPIO2**（`rockchip,gpio-bank`，`#gpio-cells=2`）
- `pinctrl/gpio@fec40000` = **GPIO3**（`rockchip,gpio-bank`，`#gpio-cells=2`）
- `pinctrl/gpio@fec50000` = **GPIO4**（`rockchip,gpio-bank`，`#gpio-cells=2`）

## 7. 电源树（40 个 regulator + 55 个 supply 引用）

**PMIC 组成**：
- `spi@feb20000/rk806single@0`：**RK806**（SPI2 CS0，1 MHz，中断经 gpio0 pin7/GPIO0_A7（`interrupts=<7 8>`），`low_voltage_threshold=3.0V`、`shutdown_voltage_threshold=2.7V`、`shutdown_temperture_threshold=160℃`、`hotdie_temperture_threshold=115℃`、`pmic-reset-func=1`、`pwrkey` 子节点、`pinctrl_rk806` 的 dvs1/2/3 引脚组），输出 DCDC_REG1..10、PLDO_REG1..6、NLDO_REG1..5 共 21 路。
- `i2c@fd880000`（I²C0）：`rk8602@42` → `vdd_cpu_big0_s0`（A76 大核0，0.55–1.05 V，2.3 ms/step，suspend 关）；`rk8603@43` → `vdd_cpu_big1_s0`（A76 大核1，同上）。
- `i2c@fea90000`（I²C1）：`rk8602@42` → `vdd_npu_s0`（NPU，0.55–0.95 V）。
- 固定/开关稳压：`vcc12v_dcin` → `vcc5v0_sys` / `vcc5v0_usbdcin` → `vcc5v0_usb` → `vcc5v0_host`；PCIe 20/30 模拟供电 4 路；`vcc_1v1_nldo_s3`；`vcc3v3-lcd0-n`；`vcc3v3-pcie30`（GPIO3_A4 使能）；`vcc-mipicsi0/1`、`vcc-mipidcphy0`、`vcc-3v3-sd-s0`（GPIO0_C2 使能）默认关闭。

| # | regulator-name | 来源 | 电压范围 | 初值 | always/boot | 使能 GPIO | 输入 (vin) |
|---|---|---|---|---|---|---|---|
| 1 | `vdd_cpu_big0_s0` | RK8602(I2C0) | 0.550 V–1.050 V | — | always-on boot-on | — | vcc5v0-sys |
| 2 | `vdd_cpu_big1_s0` | RK8603(I2C0) | 0.550 V–1.050 V | — | always-on boot-on | — | vcc5v0-sys |
| 3 | `vdd_npu_s0` | RK8602(I2C1) | 0.550 V–0.950 V | — | always-on boot-on | — | vcc5v0-sys |
| 4 | `vdd_gpu_s0` | RK806 DCDC_REG1 | 0.550 V–0.950 V | — | boot-on | — | — |
| 5 | `vdd_cpu_lit_s0` | RK806 DCDC_REG2 | 0.550 V–0.950 V | — | always-on boot-on | — | — |
| 6 | `vdd_log_s0` | RK806 DCDC_REG3 | 0.675 V–0.750 V | — | always-on boot-on | — | — |
| 7 | `vdd_vdenc_s0` | RK806 DCDC_REG4 | 0.550 V–0.950 V | 0.750 V | always-on boot-on | — | — |
| 8 | `vdd_ddr_s0` | RK806 DCDC_REG5 | 0.675 V–0.900 V | — | always-on boot-on | — | — |
| 9 | `vdd2_ddr_s3` | RK806 DCDC_REG6 | — | — | always-on boot-on | — | — |
| 10 | `vdd_2v0_pldo_s3` | RK806 DCDC_REG7 | 2.000 V | — | always-on boot-on | — | — |
| 11 | `vcc_3v3_s3` | RK806 DCDC_REG8 | 3.300 V | — | always-on boot-on | — | — |
| 12 | `vddq_ddr_s0` | RK806 DCDC_REG9 | — | — | always-on boot-on | — | — |
| 13 | `vcc_1v8_s3` | RK806 DCDC_REG10 | 1.800 V | — | always-on boot-on | — | — |
| 14 | `avcc_1v8_s0` | RK806 PLDO_REG1 | 1.800 V | — | always-on boot-on | — | — |
| 15 | `vcc_1v8_s0` | RK806 PLDO_REG2 | 1.800 V | — | always-on boot-on | — | — |
| 16 | `avdd_1v2_s0` | RK806 PLDO_REG3 | 1.200 V | — | always-on boot-on | — | — |
| 17 | `vcc_3v3_s0` | RK806 PLDO_REG4 | 3.300 V | — | always-on boot-on | — | — |
| 18 | `vccio_sd_s0` | RK806 PLDO_REG5 | 1.800 V–3.300 V | — | always-on boot-on | — | — |
| 19 | `pldo6_s3` | RK806 PLDO_REG6 | 1.800 V | — | always-on boot-on | — | — |
| 20 | `vdd_0v75_s3` | RK806 NLDO_REG1 | 0.750 V | — | always-on boot-on | — | — |
| 21 | `vdd_ddr_pll_s0` | RK806 NLDO_REG2 | 0.850 V | — | always-on boot-on | — | — |
| 22 | `avdd_0v75_s0` | RK806 NLDO_REG3 | 0.838 V | — | always-on boot-on | — | — |
| 23 | `vdd_0v85_s0` | RK806 NLDO_REG4 | 0.850 V | — | always-on boot-on | — | — |
| 24 | `vdd_0v75_s0` | RK806 NLDO_REG5 | 0.750 V | — | always-on boot-on | — | — |
| 25 | `vcc12v_dcin` | fixed | 12.000 V | — | always-on boot-on | — | — |
| 26 | `vcc5v0_sys` | fixed | 5.000 V | — | always-on boot-on | — | vcc12v-dcin |
| 27 | `vcc5v0_usbdcin` | fixed | 5.000 V | — | always-on boot-on | — | vcc12v-dcin |
| 28 | `vcc5v0_usb` | fixed | 5.000 V | — | always-on boot-on | — | vcc5v0-usbdcin |
| 29 | `pcie20_avdd0v85` | fixed | 0.850 V | — | always-on boot-on | — | NLDO_REG4 |
| 30 | `pcie20_avdd1v8` | fixed | 1.800 V | — | always-on boot-on | — | PLDO_REG1 |
| 31 | `pcie30_avdd0v75` | fixed | 0.750 V | — | always-on boot-on | — | NLDO_REG3 |
| 32 | `pcie30_avdd1v8` | fixed | 1.800 V | — | always-on boot-on | — | PLDO_REG1 |
| 33 | `vcc_1v1_nldo_s3` | fixed | 1.100 V | — | always-on boot-on | — | vcc5v0-sys |
| 34 | `vcc3v3_lcd0_n` | fixed | — | — | boot-on | — | PLDO_REG2 |
| 35 | `vcc3v3_pcie30` | fixed | 3.300 V | — | — | GPIO3_A4 (flags=0, high有效) | vcc12v-dcin |
| 36 | `vcc5v0_host` | fixed | 5.000 V | — | always-on boot-on | GPIO4_A5 (flags=0, high有效) | vcc5v0-usb |
| 37 | `vcc_mipicsi0` | fixed | — | — | — | — | — |
| 38 | `vcc_mipicsi1` | fixed | — | — | — | — | — |
| 39 | `vcc_mipidcphy0` | fixed | — | — | — | — | — |
| 40 | `vcc_3v3_sd_s0` | fixed | — | — | — | GPIO0_C2 (flags=0, high有效) | — |

**供电消费关系（consumer ← supply = regulator）**：

- `cpus/cpu@0` ← `cpu-supply` = `spi@feb20000/rk806single@0/regulators/DCDC_REG2`
- `cpus/cpu@0` ← `mem-supply` = `spi@feb20000/rk806single@0/regulators/DCDC_REG2`
- `cpus/cpu@400` ← `cpu-supply` = `i2c@fd880000/rk8602@42`
- `cpus/cpu@400` ← `mem-supply` = `i2c@fd880000/rk8602@42`
- `cpus/cpu@600` ← `cpu-supply` = `i2c@fd880000/rk8603@43`
- `cpus/cpu@600` ← `mem-supply` = `i2c@fd880000/rk8603@43`
- `dmc` ← `center-supply` = `spi@feb20000/rk806single@0/regulators/DCDC_REG5`
- `dmc` ← `mem-supply` = `spi@feb20000/rk806single@0/regulators/DCDC_REG3`
- `gpu@fb000000` ← `mali-supply` = `spi@feb20000/rk806single@0/regulators/DCDC_REG1`
- `gpu@fb000000` ← `mem-supply` = `spi@feb20000/rk806single@0/regulators/DCDC_REG1`
- `syscon@fd5d8000/usb2-phy@8000/host-port` ← `phy-supply` = `vcc5v0-host`
- `syscon@fd5dc000/usb2-phy@c000/host-port` ← `phy-supply` = `vcc5v0-host`
- `npu@fdab0000` ← `rknpu-supply` = `i2c@fea90000/rk8602@42`
- `npu@fdab0000` ← `mem-supply` = `i2c@fea90000/rk8602@42`
- `rkvenc-core@fdbd0000` ← `venc-supply` = `spi@feb20000/rk806single@0/regulators/DCDC_REG4`
- `rkvenc-core@fdbd0000` ← `mem-supply` = `spi@feb20000/rk806single@0/regulators/DCDC_REG4`
- `rkvenc-core@fdbe0000` ← `venc-supply` = `spi@feb20000/rk806single@0/regulators/DCDC_REG4`
- `rkvenc-core@fdbe0000` ← `mem-supply` = `spi@feb20000/rk806single@0/regulators/DCDC_REG4`
- `mmc@fe2c0000` ← `vqmmc-supply` = `spi@feb20000/rk806single@0/regulators/PLDO_REG5`
- `mmc@fe2c0000` ← `vmmc-supply` = `vcc-3v3-sd-s0-regulator`
- `spi@feb20000/rk806single@0` ← `vcc1-supply` = `vcc5v0-sys`
- `spi@feb20000/rk806single@0` ← `vcc2-supply` = `vcc5v0-sys`
- `spi@feb20000/rk806single@0` ← `vcc3-supply` = `vcc5v0-sys`
- `spi@feb20000/rk806single@0` ← `vcc4-supply` = `vcc5v0-sys`
- `spi@feb20000/rk806single@0` ← `vcc5-supply` = `vcc5v0-sys`
- `spi@feb20000/rk806single@0` ← `vcc6-supply` = `vcc5v0-sys`
- `spi@feb20000/rk806single@0` ← `vcc7-supply` = `vcc5v0-sys`
- `spi@feb20000/rk806single@0` ← `vcc8-supply` = `vcc5v0-sys`
- `spi@feb20000/rk806single@0` ← `vcc9-supply` = `vcc5v0-sys`
- `spi@feb20000/rk806single@0` ← `vcc10-supply` = `vcc5v0-sys`
- `spi@feb20000/rk806single@0` ← `vcc11-supply` = `spi@feb20000/rk806single@0/regulators/DCDC_REG7`
- `spi@feb20000/rk806single@0` ← `vcc12-supply` = `vcc5v0-sys`
- `spi@feb20000/rk806single@0` ← `vcc13-supply` = `vcc-1v1-nldo-s3`
- `spi@feb20000/rk806single@0` ← `vcc14-supply` = `vcc-1v1-nldo-s3`
- `spi@feb20000/rk806single@0` ← `vcca-supply` = `vcc5v0-sys`
- `saradc@fec10000` ← `vref-supply` = `spi@feb20000/rk806single@0/regulators/PLDO_REG2`
- `syscon@fd5d4000/usb2-phy@4000/otg-port` ← `phy-supply` = `vcc5v0-host`

## 8. 板级 GPIO 扩展（`gpio-innohi`，13 个控制点）

节点 compatible `gpio-innohi`，`pinctrl-0=<pinctrl/own_gpio/own-gpio-pins>`；每项 `gpios=<&gpio bank pin flags>`、`default-mode=out`、`default-value`、部分含 `boot-value`/`reset-delay`：

| 节点 | GPIO | flags | 默认 | boot 值 | label | 用途（按节点名/旧固件事实） |
|---|---|---|---|---|---|---|
| `vbyone_reset` | GPIO4_C1 (flags=0, high有效) | `0` | 1 | — | `vbyone_reset` | VBYONE 屏复位（reset-delay=50） |
| `ext_3V3` | GPIO2_C3 (flags=0, high有效) | `0` | 1 | — | `ext_3V3` | 对外 3.3 V 供电使能 |
| `led_y` | GPIO0_C5 (flags=0, high有效) | `0` | 0 | 1 | `LIGHT_BOARD_YELLOW` | 面板黄灯（切到该 GPIO） |
| `led_b` | GPIO2_B6 (flags=0, high有效) | `0` | 1 | 0 | `LIGHT_BOARD_BLUE` | 面板蓝灯 |
| `ext_12V` | GPIO2_B7 (flags=0, high有效) | `0` | 1 | — | `ext_12V` | 对外 12 V 供电使能 |
| `ext_5V` | GPIO2_C0 (flags=0, high有效) | `0` | 1 | — | `ext_5V` | 对外 5 V 供电使能 |
| `usb20_host_pwren1` | GPIO0_C4 (flags=0, high有效) | `0` | 1 | — | `USB_1` | USB2.0 HOST1 供电 |
| `usb20_host_pwren2` | GPIO3_B7 (flags=0, high有效) | `0` | 1 | — | `USB_2` | USB2.0 HOST2 供电 |
| `usb30_host_pwren` | GPIO4_B0 (flags=0, high有效) | `0` | 1 | — | `USB_3` | USB3.0 HOST 供电 |
| `ext_uart_pwr` | GPIO4_C3 (flags=0, high有效) | `0` | 1 | — | `ext_uart_pwr` | 扩展 UART 供电 |
| `GPIO1` | GPIO1_C6 (flags=0, high有效) | `0` | 1 | — | `GPIO_1` | 对外扩展 GPIO_1 |
| `GPIO2` | GPIO4_B4 (flags=0, high有效) | `0` | 1 | — | `GPIO_2` | 对外扩展 GPIO_2 |
| `GPIO3` | GPIO0_B0 (flags=0, high有效) | `0` | 1 | — | `GPIO_3` | 对外扩展 GPIO_3 |

> 对照：`vcc3v3-pcie30` 用 **GPIO3_A4**（`enable-gpios`），`vcc5v0_host` 用 **GPIO4_A5**（`gpio`，always-on），`vcc-3v3-sd-s0` 用 **GPIO0_C2**。

## 9. 显示子系统

### 9.1 显示管线节点（DTB 状态）

| 节点 | compatible | 状态 | 关键属性 |
|---|---|---|---|
| `vop@fdd90000` | | okay | VOP2，reg 0xfdd90000(+0xfdd94000)，interrupt 156，assigned clock 500 MHz |
| `dsi@fde20000` | | okay | `rockchip,rk3588-mipi-dsi2`，DC-PHY，4-lane panel@0 |
| `dsi@fde30000` | | okay | `rockchip,rk3588-mipi-dsi2`，4-lane panel@0 |
| `hdmi@fde80000` | | okay | `rockchip,rk3588-dw-hdmi`，HDMI0 TX，`enable-gpios=GPIO4_B1`，HDMI0 phy `hdptx0` |
| `hdmi@fdea0000` | | okay | `rockchip,rk3588-dw-hdmi`，HDMI1 TX，`enable-gpios=GPIO3_C7`，HDMI1 phy `hdptx1` |
| `dp@fde60000` | | okay | `rockchip,rk3588-dp`，DP1（alias dp1），`hpd-gpios=GPIO3_B0` |
| `dp@fde50000` | | disabled | `rockchip,rk3588-dp`，DP0 |
| `edp@fdec0000 / edp@fded0000` | | disabled | 两个 eDP 控制器均 disabled（`panel-edp0` 节点本身 okay，实际 eDP 走 DP1/LVDS 桥） |
| `hdmirx-controller@fdee0000` | | okay | `rockchip,rk3588-hdmirx-ctrler`，HDMI IN，`hdmirx-det-gpios=GPIO3_B3`（低有效），/dev/hdmirx + hdcp 节点 |
| `pwm@febe0020` | | okay | backlight0 的 PWM（period 25,000 ns），enable=GPIO3_A5 |
| `pwm@febe0000` | | okay | backlight1 的 PWM，enable=GPIO3_A6 |
| `pwm@febe0030` | | okay | backlight2 的 PWM |
| `pwm@fd8b0010` | | okay | pwm-fan 散热风扇 PWM（period 50,000 ns，cooling-levels 0/50/100/150/200/255） |
| `pwm@fd8b0030` | | okay | `rockchip,remotectl-pwm`（红外遥控接收 PWM） |

### 9.2 `/lcd_param` 逻辑路由表（DTB 内建）

| 子节点 | lcd_type | source | 其他 |
|---|---|---|---|
| `bridge_null` | — | `—` | — |
| `dsi0_to_lvds` | 7 | `dsi@fde20000` | bridge=i2c@feca0000/gm8775@2c |
| `hdmi0_to_hdmi1` | 2 | `hdmi@fdea0000` | — |
| `vbyone_to_hdmi0` | 9 | `hdmi@fde80000` | — |
| `mipi0` | 1 | `dsi@fde30000` | backlight=backlight2 |
| `lcd0` | — | `—` | backlight=backlight0 |
| `lcd1` | — | `—` | backlight=backlight1 |
| `lcd_type_1` | — | `—` | dev_name=DSI |
| `lcd_type_2` | — | `—` | dev_name=HDMI |
| `lcd_type_3` | — | `—` | dev_name=eDP |
| `lcd_type_4` | — | `—` | dev_name=DSI |
| `lcd_type_5` | — | `—` | dev_name= |
| `lcd_type_6` | — | `—` | dev_name= |
| `lcd_type_7` | — | `—` | dev_name=DSI |
| `lcd_type_8` | — | `—` | dev_name= |
| `lcd_type_9` | — | `—` | dev_name=HDMI |
| `lcd_type_10` | — | `—` | dev_name=eDP |

`lcd_type_N` 映射：1=DSI(mipi0)、2=HDMI、3=eDP、4=DSI(mipi1)、7=DSI、9=HDMI、10=eDP（`dev_name` 原文见 `dts/ynh733.dts` 的 `/lcd_param`）。

### 9.3 面板 / 背光 / 桥片

| 节点 | 状态 | 关键参数 |
|---|---|---|
| `dsi@fde20000/panel@0` | okay | dsi,lanes=[4]，dsi,flags=[2563]，dsi,format=[0]，reset-delay-ms=[10]，enable-delay-ms=[10]，prepare-delay-ms=[10]，unprepare-delay-ms=[10]，disable-delay-ms=[60]，backlight=[231]，enable=GPIO1_C4 (flags=0, high有效)，reset=GPIO3_C6 (flags=1, low有效) |
| `dsi@fde30000/panel@0` | okay | dsi,lanes=[4]，dsi,flags=[2563]，dsi,format=[0]，reset-delay-ms=[60]，enable-delay-ms=[60]，prepare-delay-ms=[60]，unprepare-delay-ms=[60]，disable-delay-ms=[60]，init-delay-ms=[60]，backlight=[239]，enable=GPIO1_B2 (flags=0, high有效)，reset=GPIO3_A1 (flags=1, low有效) |
| `panel-edp0` | okay | enable-delay-ms=[120]，prepare-delay-ms=[120]，unprepare-delay-ms=[120]，disable-delay-ms=[120]，backlight=[459]，enable=GPIO1_A4 (flags=0, high有效) |
| `panel-edp1` | disabled | enable-delay-ms=[120]，prepare-delay-ms=[120]，unprepare-delay-ms=[120]，disable-delay-ms=[120]，backlight=[231] |

| `backlight0` | okay | pwms=[442, 0, 25000, 0]（pwm 周期 25,000 ns），default-brightness-level=[200]，enable-gpios=GPIO3_A5 (flags=0, high有效) |
| `backlight1` | okay | pwms=[464, 0, 25000, 0]（pwm 周期 25,000 ns），default-brightness-level=[200]，enable-gpios=GPIO3_A6 (flags=0, high有效) |
| `backlight2` | okay | pwms=[465, 0, 25000, 0]（pwm 周期 25,000 ns），default-brightness-level=[200]，enable-gpios=— |
| `i2c@feca0000/gm8775@2c` | okay | **GM8775 LVDS 桥**（DSI→LVDS）：`clock-frequency=130 MHz`，`hactive=1920, vactive=1080`，hfp=72/hsync=24/hbp=24，vfp=20/vsync=4/vbp=20，`lcd_lvds_channel=1`（双通道），`lcd_bus_format=0`(VESA-24)，`lcd_lvds_swap=0`，`lcd_test_mode=0`，I²C 地址 0x2C |

### 9.4 Android 显示配置事实

- `ro.sf.lcd_density=160`；`vendor.hwc.device.primary=DSI`，`vendor.hwc.device.extend=HDMI-A,eDP`；`vendor.hwc.compose_policy=1`；`ro.hardware.egl=mali`；`vendor.gralloc.disable_afbc=0`；`vendor.rk.hdmi_enable=true`；`ro.vendor.hdmi_settings=true`；`display_settings.xml`: `local:1` forcedDensity=240，shouldShowIme=true。
- `HwComposerEnv.xml` v1.1.1：默认 `Mode=0`（不拼接）但声明 4 connector 拼接示例 `FbWidth=11520, FbHeight=1080, ConnectorCnt=4`（HDMI-A-1 3840 + HDMI-A-2 1920 + HDMI-A-3 1920 + DP-1 3840）。
- `lcd_param_rk3588.txt`（system/etc，`ro.sys.own_lcd_param_txt=lcd_param_rk3588.txt`）：`board=ynh733`，`lcd0_type=2`(HDMI)，`lcd1_type=0`，`lcd2_type=0`；lcd0/1/2 时序 1920×1080@148 MHz（lcd1 140 MHz 变体），`lcd*_pwm_pol=1`，`backlight_min=10/max=255`；`mipi_lcd_index=0`；`default_volume=200`、`max_volume=255`；`lcd_density=160`；`lcd_actual_x/y=0`、`lcd_h/v_flip=0`。
- `lcd_mipi_param.txt`：MIPI 初始化序列（0x39/0x15 写命令，长度 5,324 B），`tp_gt911_param.txt`：GT911 触摸配置串（0x62…，176 B）。
- `/private` 分区文本（优先于 txt 的出厂屏参）：`board@ynh733:lcd0_type@3:lcd1_type@2:lcd2_type@0`，lcd0/lcd1 1920×1080@148 MHz（hbp148/hfp88/hspw44/vfp4/vbp36/vspw5），lcd2 1920×1080@148 MHz（hbp60/hfp480/hspw20/vfp20/vbp40/vspw20），`lcd0_lvds_channel@0`、`lcd1_lvds_channel@1`，`lcd0_pwm_pol@1`、`backlight_min@10`、`backlight_max@255`，`mipi_lcd_index@0`，`default_volume@100`、`max_volume@140`，`lcd_density@160`，`lcd_actual_x/y@0`、`lcd_h/v_flip@0`。

## 10. 音频

- **主声卡 `rockchip-es8388`**（`es8388-sound`, compatible `rockchip,multicodecs-card`）：
  - codec：**Everest ES8388**（`i2c@fec90000/es8388@11`，I²C7，0x11，`everest,es8388`/`everest,es8323`，MCLK 12.288 MHz 来自 `assigned-clock-rates=0xbb8000`，`clock-names=mclk`）
  - CPU DAI：`i2s@fe470000`（I²S-TDM，`rockchip,mclk-fs=256`，`rockchip,format=i2s`）
  - 控制脚：`hp-det-gpio=GPIO1_D5 (flags=0, high有效)`（耳机检测），`spk-con-gpio=GPIO3_B1 (flags=0, high有效)`（功放使能），`hp-con-gpio=GPIO1_D2 (flags=0, high有效)`（耳机通道使能），`hp-det` 走 SARADC 通道 3（`io-channels=<saradc 3>`，`adc-detect`，`keyup-threshold-microvolt=1800000`，poll 100 ms）
  - 音频路由：Headphone→LOUT1/ROUT1（+Headphone Power），Speaker→LOUT2/ROUT2（+Speaker Power），Main Mic→LINPUT1/LINPUT2，Headset Mic→RINPUT1/RINPUT2
  - 播放键：`play-pause-key`（gpio keys，`linux,code=164`，2.0 V 阈值）
- **HDMI1 音频**：`hdmi1-sound`（`rockchip,hdmi`，card `rockchip-hdmi1`，CPU `i2s@fddf4000`，codec `hdmi@fdea0000`，mclk-fs=128，jack-det）—— **okay**。
- **HDMI IN 音频**：`hdmiin-sound`（card `rockchip-hdmiin`，CPU `i2s@fddf8000`，bitclock/frame master=`hdmirx`，mclk-fs=128）—— **okay**。
- `hdmi0-sound`、`dp0-sound`、`dp1-sound`、`spdif-tx0/1-sound` 均 disabled；`acodec`、`spdif`、`pdm` 节点存在但未启用为声卡。
- Android：`audio.primary.rk30board.so`（+`audio.primary.default.so`、`audio.usb.default.so`、`audio.r_submix.default.so`、`android.hardware.audio@7.0-impl.so`），`audio_policy_configuration.xml`、`mixer_paths.xml`（`Playback Path`/`Capture MIC Path`/`Voice Call Path`/`Voip Path`，SPK/HP_NO_MIC/Main Mic/BT Sco Mic…）、`default_volume_tables.xml`、`ro.audio.monitorOrientation=true`。

## 11. 摄像头（仅 ynh733，ynh732 全链 disabled）

| 器件 | 总线/地址 | 复位 GPIO | 模块信息 | 接入链路 |
|---|---|---|---|---|
| **GC2093**（`galaxycore,gc2093`） | `i2c@feab0000`（I²C3）0x7E | reset=GPIO1_A7 (flags=1, low有效)（低有效） | index=0，facing=front，`YT-RV1109-2-V1` / `40IR-2MP-F20`，xvclk | D-PHY `csi2-dphy1` → `mipi2-csi2@fdd30000` → `rkisp0-vir2`/`rkisp@fdcb0000`（+`rkcif`） |
| **GC2053**（`galaxycore,gc2053`） | `i2c@feab0000`（I²C3）0x37 | reset=GPIO1_B0 (flags=1, low有效)（低有效） | index=1，facing=front，同模块 | D-PHY `csi2-dphy2` → `mipi3-csi2@fdd40000` → `rkisp1-vir0`/`rkisp@fdcc0000` |

- 摄像头 ISP/采集：`rkisp@fdcb0000`、`rkisp@fdcc0000`（`rockchip,rk3588-rkisp`）、`rkcif@fdce0000`、`rkcif-mipi-lvds2/3` + `-sditf`、`rkisp0-vir2`/`rkisp1-vir0`，以及对应 IOMMU `iommu@fdcb7f00/fdcc7f00/fdce0800` 全部 **okay**。
- 对应的 `pinctrl`、`power-domains`、`xvclk` 时钟均在 DTB 中启用；camera HAL：`camera.rk30board.so` + `android.hardware.camera.provider@2.4`（legacy/0 + external/0），`camera3_profiles.xml`（194 KB，含各摄像头 profile）、`external_camera_config.xml`。
- `vendor/firmware/*.rkl`（RK1608 ISP 固件 4 个：`fw_rk1608_bypass.rkl`、`fw_rk1608_ov2718_1frame.rkl`、`fw_rk1608_ov2718_2frame.rkl`、`preisp_imx327.rkl`）仅随镜像打包，DTB 无任何 RK1608 节点，实际摄像头为 GC2053/GC2093。

## 12. 触摸 / RTC / ADC / 红外 / 风扇 / LED / MCU

- **触摸**：`i2c@feaa0000/gt9xx@14`（I²C2，Goodix GT9xx，0x14），`goodix,rst-gpio=GPIO0_C6 (flags=0, high有效)`，`goodix,irq-gpio=GPIO0_D3 (flags=8, irq低电平有效)`，`swap-x/y=0`，176 B `goodix,cfg-group` 配置；内核模块 `goodix_gt9xx.ko`（1,519,344 B，vendor_dlkm）；`tp_gt911_param.txt` 另存 GT911 配置串；触摸屏由 `pinctrl/touch/touch-gpio` 控制。
- **RTC**：`i2c@fec80000/pcf8563@51`（I²C6，NXP PCF8563，0x51，32.768 kHz 时钟输出 `pcf8563`，`wakeup-source`，`pinctrl/pcf8563/pcf8563-int`），同时作为 WiFi/BT/SDIO 的 `ext_clock` 源；`ro.innohi.rtc` 由 `modules/innohi_common_modules.xml` 的 `module_rtc` 支持（定时开关机）。
- **SARADC**：`saradc@fec10000`（`rockchip,rk3588-saradc`），`vref-supply`；通道 3 用于耳机/按键检测。`adc-keys` 节点 **disabled**。
- **红外**：`mcu_s105@40` 的 `ir_pwr_code0=<0x20df 0x0b>`、`ir_pwr_code1=<0xcc1d 0x00>`、`ir_pwr_code2=<0xff 0x0f>`（红外发射/接收编码）；`pwm@fd8b0030` 为 `rockchip,remotectl-pwm`（红外遥控接收）。
- **风扇**：`pwm-fan`（PWM `pwm@fd8b0010`，周期 50,000 ns，`cooling-levels=<0,50,100,150,200,255>`，`#cooling-cells=2`）。
- **LED**：`gpio-innohi/led_y`（GPIO0_C5 (flags=0, high有效)，label `LIGHT_BOARD_YELLOW`，default 0，boot-value 1）、`led_b`（GPIO2_B6 (flags=0, high有效)，label `LIGHT_BOARD_BLUE`，default 1，boot-value 0）；Android `lights-rockchip.rc` / lights HAL。
- **MCU**：`i2c@feac0000/mcu_s105@40`（I²C4，0x40，`innohi,mcu_s105`），`wdt_timeout=60`（秒），`mcu,system-power-controller`（负责整机开关机/看门狗），`ir_pwr_code*` 见上；`ro.innohi` 支持 RTC 定时开关机（`module_rtc`）。原厂 Android 中无用户态 MCU 守护进程（对比 Debian 线有 `mcuDaemon.sh`）。
- **USB 4G/GPS 模块**（`system/etc/innohi_common_modules.xml`）：`Fibocom MC66x`、`YUGA CLM920`、`Quectel EC200S`、`5G Quectel RG200U`、`5G Meig SRM821`（`libreference-ril-*.so` 均随 vendor 提供）；GPS `yuga`/`ublox`/`quectel`（`gps.yuga.default.so`）；`ro.telephony.default_network=9`，`ril.fibocom.NetifName=lte0`，`/dev/ttyUSB0`。

## 13. WiFi / 蓝牙

- **WiFi**：`wireless-wlan`（`wlan-platdata`，`wifi_chip_type="ap6398s"` → AP6398S（BCM43752 系 PCIe/SDIO 模组，本板走 SDIO）），`WIFI,host_wake_irq=GPIO0_B2 (flags=0, high有效)`；SDIO 控制器 `mmc@fe2d0000`；`sdio-pwrseq`（`reset-gpios=GPIO4_C2 (flags=1, low有效)` 低有效，`post-power-on-delay-ms=200`，`clocks=pcf8563 ext_clock`）；`pinctrl`：`wifi-host-wake-irq`（gpio0 pin10）、`wifi-enable-h`（gpio4 pin18）。
- **WiFi 驱动/固件**：`vendor_dlkm/lib/modules/bcmdhd.ko`（3,065,608 B）+ `dhd_static_buf.ko`（20,520 B），`modules.dep`: `bcmdhd.ko → dhd_static_buf.ko`；`wifi.interface=wlan0`，`ro.wifi.sleep.power.down=true`，`persist.wifi.sleep.delay.ms=0`；`init.connectivity.rc` 将 `/sys/module/bcmdhd/parameters/{firmware_path,nvram_path}` 交给 wifi 用户；HAL `android.hardware.wifi@1.0-service` + `libwifi-hal-bcm.so`（另有 `libwifi-hal-aic.so`/`-rtk`/`-bes` 与 `aic8800_*.ko` 备用）；`vendor/etc/wifi/wpa_config.txt` 首段为 `[broadcom]`。
- **本镜像内 WiFi 固件文件**（`vendor/etc/firmware`，291 个文件 36.8 MB，通用合集；板级相关）：`AP6275P_NVRAM_V1.1_20200702.txt` 与 `nvram_AP6275P.txt`（7,335 B，内容相同）、`nvram_ap6275pr3.txt`、`nvram_ap6275s.txt`、`nvram_ap6398s.txt`（6,499 B）、`nvram_ap6398sa/sr3/sv/sv3.txt`、`fw_bcm43752a2_pcie_ag.bin`(936,074 B)/`fw_bcm43752a2_ag.bin`(845,622 B)、`clm_bcm43752a2_ag.blob`/`clm_bcm43752a2_pcie_ag.blob`（30,993 B）、`fw_bcm4359c51a2_ag.bin`、`fw_bcm4375b4_pcie_ag.bin` 等；另有大量与板卡无关的 Realtek/RK/RTL 固件（完整清单见 `filelists/vendor-files.txt` 中 `/etc/firmware/` 行）。
- **蓝牙**：`wireless-bluetooth`（`bluetooth-platdata`）：`BT,reset_gpio=GPIO2_C1 (flags=0, high有效)`、`BT,wake_gpio=GPIO4_C6 (flags=0, high有效)`、`BT,wake_host_irq=GPIO0_A0 (flags=0, high有效)`、`uart_rts_gpios=GPIO4_C4`（低有效）、`clocks=pcf8563 ext_clock`；`uart9`（alias `serial9=/serial@febc0000`，即 `/dev/ttyS9`）状态 **okay**，`pinctrl-0` 含 `uart9m0-rtsn / bt-reset-gpio / bt-wake-gpio / bt-irq-gpio`，pinctrl-1 为 `uart9-gpios`。
- **蓝牙软件栈**：`vendor/etc/bluetooth/rtkbt.conf`（Realtek H5 栈：`UartPort=/dev/ttyS9`、`BtDeviceNode=?/dev/ttyS1:H5`、`FwPatchFilePath=/vendor/etc/firmware/`、`RtkBtAutoRestart=true`、`BtSnoopFileName=/data/misc/bluedroid/btsnoop_hci.cfa`），`bt_vendor.conf`（`UartPort = /dev/ttyS9`）；`ro.rk.bt_enable=true`，`persist.bluetooth.rtkcoex=true`，`persist.bt.power.down=true`，`bluetooth.enable_timeout_ms=11000`；`init.connectivity.rc` 调 `/proc/bluetooth/sleep/{lpm,btwrite}` 并设 `ro.bt.bdaddr_path=/data/misc/bluetooth/bdaddr`；`rtkbt` 与 `bcmdhd` 同时在 `modules.load`，BT 固件候选 `BCM4359C0.hcd`、`BCM4375B1.hcd`、`BCM4359C0-CYW.hcd` 等（蓝牙芯片实为 Broadcom，与 AP6398S 配套；Realtek 配置为通用套件遗留）。
- **AIC8800 备用 WiFi/BT**：`vendor_dlkm/lib/modules/aic8800_bsp.ko`(134,088 B)、`aic8800_fdrv.ko`(669,496 B)、`aic8800_btlpm.ko`(41,392 B)，`modules.dep`: fdrv/btlpm→bsp；`vendor/lib64/libwifi-hal-aic.so`、`libbt-vendor-aic.so`；`vendor/etc/firmware/aic_userconfig*.txt`、`fmacfw*8800*` 等；`init.insmod.cfg` 也显式 `insmod /vendor/lib/modules/aic8800_bsp.ko`（但该路径经符号链接指向 vendor_dlkm，仅 bsp 被重复 insmod 一次）。

## 14. 内核模块、init 与 Android 根文件系统要点

**vendor_dlkm/lib/modules（8 个 .ko + 4 个索引，`/vendor/lib/modules` 是指向它的符号链接）**：

| 模块 | 字节 | 说明 |
|---|---|---|
| `bcmdhd.ko` | 3065608 | Broadcom WiFi (AP6398S/AP6275P) |
| `dhd_static_buf.ko` | 20520 | bcmdhd 依赖：静态缓冲区 |
| `r8168.ko` | 641448 | Realtek RTL8168 PCIe 千兆网卡 |
| `r8168_1.ko` | 641448 | 第二份 r8168（双网口/双实例） |
| `goodix_gt9xx.ko` | 1519344 | Goodix GT9xx 触摸 |
| `aic8800_bsp.ko` | 134088 | AIC8800 WiFi/BT 底座 |
| `aic8800_fdrv.ko` | 669496 | AIC8800 WiFi 驱动 |
| `aic8800_btlpm.ko` | 41392 | AIC8800 BT LPM |

- `modules.load = r8168_1.ko r8168.ko bcmdhd.ko dhd_static_buf.ko aic8800_bsp.ko aic8800_fdrv.ko aic8800_btlpm.ko`；`modules.softdep`: `pre: aic8800_bsp`（见文件）。
- `vendor/etc/init.insmod.cfg`（由 `vendor/bin/init.insmod.sh` 解析）列出 `bifrost_kbase.ko / midgard_kbase.ko / mali_kbase.ko / rk30_mirroring.ko / rk29-ipp.ko / pvrsrvkm.ko / rknpu.ko / rknpu-clang.ko / aic8800_bsp.ko` —— 其中 GPU/RGA/NPU 的 8 个 `.ko` 文件不在镜像的 vendor 分区，也不在 vendor_dlkm（只有 `aic8800_bsp.ko` 存在于 vendor_dlkm）；脚本对缺失文件会跳过，对应功能由内核内置驱动提供。
- **fstab.rk30board**：`system/vendor/odm/system_ext/product/vendor_dlkm/odm_dlkm` 均为 super 逻辑分区（`wait,logical,first_stage_mount`, ro ext4）；`cache` ext4 noatime/discard；`metadata` formattable；`userdata` ext4 软件 FBE（`fileencryption=software,quota,reservedsize=128M,checkpoint`）；`zram0` swap 50%；`/devices/platform/*usb*`、`*.sata*`、`*.pcie*`、`fe2c0000.mmc` 自动挂载（voldmanaged `usb/sata/pcie/sdcard1`）。
- **init**：`init.rk30board.rc`（~13 KB，`/vendor/bin/abc`、`displayd`、`shutdownanim`、`flash_img.sh`、`read_pcie_info.sh`、`rk_store_keybox` 等服务，`/sys/class/rkwifi/{driver,power,chip,preload}`、`/sys/class/hdmirx/hdmirx/edid`、`usb20_otg` 节点权限）；`init.rk3588.rc`；`init.rockchip.rc`；`init.rk30board.usb.rc`；`init.connectivity.rc`；`init.mount_all.rc`；`init.rk30board.environment.rc`；`init/compat` 等。
- **VINTF manifest**（target-level 6，sepolicy 32.0）：audio 7.0、audio.effect 7.0、bluetooth 1.0、camera.provider 2.4（legacy/0 + external/0）、graphics.allocator 4.0、graphics.composer 2.1、graphics.mapper 4.0、health 2.1、media.omx 1.0、radio 1.1（slot1/slot2）+ radio.config 1.0、sensors 1.0、tv.input 1.0；另有 `system_ext/vintf/manifest.xml`。
- **HAL 库**（vendor/lib64/hw）：`audio.primary.rk30board.so`、`audio.usb.default.so`、`camera.rk30board.so`、`gps.yuga.default.so`、`gralloc.default.so`、`hwcomposer.rk30board.so`、`sensors.rk30board.so`、`vibrator.default.so`、`vulkan.rk3588.so`、`android.hardware.bluetooth@1.0-impl.so`、`rockchip.hardware.neuralnetworks@1.0-impl.so`、`rockchip.hardware.outputmanager@1.0-impl.so`、`rockchip.hardware.tv.input@1.0-impl.so`、`tv_input.rockchip.so`、`hw_output.default.so`、`android.hardware.camera.provider@2.4-impl.so`、`android.hardware.graphics.{allocator@4.0,mapper@4.0}-impl-bifrost.so`、`android.hardware.health@2.0-impl-2.1.so`、`android.hardware.weaver@1.0-impl.so`、`libreference-ril-*.so`（5 种 4G/5G 模块）。
- **厂商关键属性**（vendor/build.prop）：`persist.ynh.product=YNH-RK3588`、`ro.innohi.dts0..3=ynh732;ynh732_m.2;ynh733;ynh733_m.2`、`ro.board.platform=rk3588`、`ro.soc.model=RK3588`、`ro.rk.screenoff_time=2147483647`（常亮）、`persist.sys.zram_enabled=1`、`ro.rk.ethernet_settings=true`、`ro.rk.hdmi_enable=true`、`ro.vendor.hdmi_settings=true`、`ro.innohi.eth_tether=true`、`ro.innohi.eth_static_ip_check=true`、`ro.innohi.wifi_tether_save=true`、`persist.hotspot.ip=192.168.20.1/24`、`ro.product.ota.host=192.168.1.1:8888`、`persist.sys.locale=zh-CN`、`persist.sys.timezone=Europe/Berlin`、`ro.sf.lcd_density=160`、`ro.sf.camera0_defIdx=41`、`innohi.camera.rot*` 旋转表、`persist.sys.usb.config=none`（developer 默认）、`ro.factory.hasGPS=false`、`ro.factory.without_battery=false`、`ro.boot.noril=false`、`vendor.rild.libpath=/vendor/lib64/librk-ril.so`。
- **系统配置**：`system/etc` 含 `factory_test_config_ynh732.json`/`ynh733.json`（产测项：wifi/eth/uart ttyS0,1,3,4,5,7,8/ spk/mic/sd/rtc/can/gpio1..3(..4)，ynh733 为 3 个 gpio，ynh732 为 4 个）、`lcd_param_rk3588.txt`、`lcd_mipi_param.txt`、`tp_gt911_param.txt`、`mixer_paths.xml`、`rt_audio_config.xml`、`rt_video_config.xml`、`operator_table`、`ueventd.rc`；`system/build.prop` 与 `product/system_ext/odm/vendor_dlkm/odm_dlkm` 的 build.prop 均在该目录。
- **文件数/体积**：system 3,042 文件 980.6 MB；system_ext 67 文件 153.6 MB；product 370 文件 1,084.4 MB；vendor 1,478 文件 290.6 MB；odm 50 文件 314.5 MB；vendor_dlkm 16 文件 6.4 MB；odm_dlkm 4 文件 0.0 MB。

## 15. 热管理与 OPP

- **thermal-zones（7 个）**：`soc-thermal`（trips：passive 75 ℃ / passive 85 ℃ / critical 115 ℃，hysteresis 2 ℃，polling 1000 ms，`sustainable-power=2100 mW`，cooling-maps 指向 `cpus/cpu@0`、`cpus/cpu@400`、`cpus/cpu@600`、`gpu@fb000000` 等）；`bigcore0-thermal`、`bigcore1-thermal`、`littlecore-thermal`、`center-thermal`、`gpu-thermal`、`npu-thermal`（均 `polling-delay=1000 ms`、`polling-delay-passive=20 ms`，仅引用各自温度传感器，未单独定义 trip，随 SoC 热区策略）。
- **风扇**：`pwm-fan` 6 档 cooling device（PWM `pwm@fd8b0010`）。
- **OPP 表**：`cluster0-opp-table`（A55，9 档，最高 1.8 GHz）、`cluster1-opp-table`/`cluster2-opp-table`（A76，各 14 档，最高 2.4 GHz）、`dmc-opp-table`（DDR，4 档，最高 2,750 MHz）、`gpu-opp-table`（8 档，最高 1.0 GHz）、`npu-opp-table`（8 档，最高 1.0 GHz）、`venc-opp-table`（1 档 800 MHz）。

## 16. 计数与完整性

- DTB（ynh733）：1,539 个节点；`/` 下顶层节点 398 个；`pinctrl/` 下 178 个引脚组；DTB 启用（status=okay）带 compatible 的设备 350 个；i2c 总线 9（8 启用）、SPI 6（1 启用）、UART 10（9 启用）、GPIO 控制器 5（GPIO0–4）。
- 40 个 regulator、37 个 supply 消费引用（另有 51 条原始 supply 引用）、13 个 gpio-innohi 控制点、5 个保留内存区、71 个 aliases。
- vendor/etc/firmware 291 个文件（36.8 MB）；vendor/etc/usb_modeswitch.d 476 个规则；vendor/etc/init 45 个 rc + 底层 `init/hw`；vendor/etc/camera 99 个文件；vendor/etc/permissions 30 个；vendor/etc/vintf 22 个。

## 17. M.2 插槽 / NVMe（PCIe 3.0 x4）节点定义与启用条件

> 本节全部结论来自镜像字节：三份 DTB、boot 内核内嵌 IKCONFIG、`u-boot.itb` 字符串、`vendor/build.prop`、`vendor/etc/fstab*`。镜像内**没有**任何实际 NVMe 盘体信息（型号/容量/序列号/SMART/命名空间/分区），boot ramdisk 中 `nvme` 出现 0 次（`pcie` 3 处，来自 fstab）。

**（1）DTB 节点（三份 DTB 都有，`dts/ynh733.dts` 行号 L9144 / L9412 / L9930）**

| 节点 | 关键属性 | ynh733（出厂默认） | ynh732 | rk-kernel-evb7 |
|---|---|---|---|---|
| `pcie@fe150000` | `rockchip,rk3588-pcie` + `snps,dw-pcie`；`reg=<0x0 0xfe150000 0x10000 0xa 0x40000000 0x400000>`（APB 64 KiB + DBI 64 MiB）；`max-link-speed=3`（Gen3）、`num-lanes=4`、`num-viewport=8`；`reset-gpios=GPIO4_B6`；`vpcie3v3-supply=vcc3v3-pcie30`；`phys=phy@fee80000` | **disabled** | **okay** | disabled |
| `phy@fee80000` | `rockchip,rk3588-pcie3-phy`；`reg=<0x0 0xfee80000 0x20000>`；`rockchip,pcie30-phymode` | **disabled**，phymode=`0x4` | **okay**，phymode=`0x0`（4 lane） | disabled，phymode=`0x4` |
| `vcc3v3-pcie30` | `regulator-fixed`，`regulator-name=vcc3v3_pcie30`，3.3 V（`0x325aa0` µV），`gpios=GPIO3_A4`，`enable-active-high`，`startup-delay-us=5000`，`vin-supply=vcc12v_dcin`，无 `regulator-boot-on` | 节点在（随 PCIe 驱动取电使能） | 同左 | 同左 |

- 模拟供电：`pcie30-avdd0v75`（0.75 V，`0xb71b0` µV）、`pcie30-avdd1v8`（1.8 V，`0x1b7740` µV）为 fixed + `regulator-boot-on` + `regulator-always-on`，vin 分别接 RK806 的 NLDO3 / PLDO1（见 §7 第 31–32 行）。
- `pinctrl` 下保留 `pcie30x4` 管脚组（`pcie30x4m0-pins`、`pcie30x4-button-rstn` 等）；三份 DTB 都有。
- `ynh732` 与 `ynh733` 的上述 3 节点逐属性比对：**仅 `status` 与 `rockchip,pcie30-phymode` 不同**，reg/时钟/复位/GPIO/供电引用完全一致（phandle 数值因节点顺序不同）。
- 引脚占用：ynh733 DTS 全文里 `GPIO3_A4` 只出现在 `vcc3v3-pcie30.gpios`，`GPIO4_B6` 只出现在 `pcie@fe150000.reset-gpios`，未被双摄/显示/无线等节点占用。
- `pcie@fe160000`（Gen3 x2，`num-lanes=2`）三份 DTB 均 disabled，与 M.2 x4 通道无关；`pcie@fe170000`/`pcie@fe180000` 为 Gen2 x1（RTL8168 等）。
- **板型差异**：`ynh732` 启用 M.2（`pcie@fe150000`/`phy@fee80000` okay），但把双摄链路全部 disabled（`i2c@feab0000`、`csi2-dphy0-hw/1/2`、`mipi2/3-csi2`、`rkcif*`、`rkisp@fdcb0000/fdcc0000`、`iommu*`）；`ynh733` 正相反（双摄 okay、M.2 disabled）。要在 ynh733 上保留摄像头同时用 M.2，需基于 ynh733 DTB 单独打开，不能直接套 ynh732 DTB。

**（2）内核内置配置（boot 内核 5.10.160 内嵌 IKCONFIG）**

- 已内置（`=y`）：`CONFIG_PCI`、`CONFIG_PCIE_ROCKCHIP`、`CONFIG_PCIE_ROCKCHIP_HOST`、`CONFIG_PCIE_DW_HOST`、`CONFIG_PCIE_DW_ROCKCHIP`、`CONFIG_PHY_ROCKCHIP_SNPS_PCIE3`、`CONFIG_PHY_ROCKCHIP_PCIE`、`CONFIG_PCIEPORTBUS`、`CONFIG_PCI_MSI`、`CONFIG_NVME_CORE`、`CONFIG_BLK_DEV_NVME`。
- 未启用：`CONFIG_PCIEAER`、`CONFIG_NVME_MULTIPATH`、`CONFIG_NVME_HWMON`、`CONFIG_NVME_TCP`、`CONFIG_PCI_ENDPOINT`、`CONFIG_PCI_HOST_GENERIC`、`CONFIG_ROCKCHIP_PCIE_DMA_OBJ`。
- 因此 NVMe 驱动已编进内核，`vendor_dlkm` 无 `nvme.ko`；`modules.load` 的 8 个 `.ko` 全是 WiFi/BT/以太网/触摸。

**（3）U-Boot 的 `_m.2` 动态启用逻辑**

- `u-boot.itb` 内 `uboot.bin` 含源码路径 `innohi/lcd_param_parse.c`、函数符号 `parse_rk3588_board_pcie_m2`、字面量 `_m.2`，以及日志串 `set /phy@fee80000/ okay`、`/phy@fee80000 set rockchip,pcie30-phymode 0x0`、`set /pcie@fe150000/ okay`。
- `vendor/build.prop`：`ro.innohi.dts0=ynh732`、`dts1=ynh732_m.2`、`dts2=ynh733`、`dts3=ynh733_m.2`；`system/etc/lcd_param_rk3588.txt` 第 3 行注释：`####RK3588 M.2接口支持，需要在board 加上 _m.2 , 例如 ynh732_m.2 才能使用 M.2接口的固态硬盘`。
- 启动镜像内实际只有 3 份 DTB（RSCE 资源：`rk-kernel.dtb`、`ynh732.dtb`、`ynh733.dtb`；末尾追加 blob：ynh732 专用 276,514 B、通用 EVB7 281,092 B、ynh733 专用 280,980 B），**没有独立的 `_m.2` DTB 文件**；`_m.2` 由 U-Boot 按板名动态改写上述节点。
- 当前 `/private`：`board@ynh733:...`（无 `_m.2` 后缀）→ 默认走 `ynh733.dtb`，M.2 通路关闭。

**（4）Android 侧 NVMe 线索（无实际盘数据）**

- `rootfs/vendor/etc/fstab.rk30board`：
  ```
  # For pcie ssd
  /devices/platform/*.pcie* auto vfat defaults voldmanaged=pcie:auto
  ```
- `rootfs/vendor/etc/fstab`（61 B，两行且第 2 行无挂载点，疑似工厂测试残留）：
  ```
  /dev/block/by-name/private1 /mnt/private1
  /dev/block/nvme0n1
  ```
- 结论：内核枚举出 `/dev/block/nvme0n1` 后，原厂只配了 `voldmanaged=pcie:auto`（可移动盘语义），**不会自动作为 Android 内部存储/应用存储挂载**；当前系统 `userdebug` + permissive，可在 root shell 手动分区/格式化/挂载；要自动挂载或给应用用需改 `fstab`/vold 配置。

**（5）在 ynh733 DTB 上打开 M.2 的最小改动**

见 `dts/m2-nvme-enable.patch`（针对 `android/dts/ynh733.dts` 的 unified diff，2 个节点共 3 行）：

| 位置 | 改前 | 改后 |
|---|---|---|
| `pcie@fe150000.status` | `"disabled"` | `"okay"` |
| `phy@fee80000.status` | `"disabled"` | `"okay"` |
| `phy@fee80000.rockchip,pcie30-phymode` | `<0x04>` | `<0x00>` |

DTS 方式（已验证：应用补丁后 `dtc 1.6.1` 编译通过，输出 280,972 B，比原 280,980 B 少 8 B，即两处 `"disabled"`→`"okay"` 的字符串差）：

```sh
cd android/dts
cp ynh733.dts /tmp/ynh733-m2.dts
patch /tmp/ynh733-m2.dts < m2-nvme-enable.patch
dtc -I dts -O dtb -o /tmp/ynh733-m2.dtb /tmp/ynh733-m2.dts
```

二进制 DTB 方式（不改 DTS，已验证等价，输出同为 280,972 B）：

```sh
cp ynh733.dtb ynh733-m2.dtb
fdtput -t s ynh733-m2.dtb /pcie@fe150000 status okay
fdtput -t s ynh733-m2.dtb /phy@fee80000 status okay
fdtput -t u ynh733-m2.dtb /phy@fee80000 rockchip,pcie30-phymode 0
```

- 重新打包：需把新 DTB 替换回 `boot.img` 中对应 ynh733 的槽位（末尾追加 blob 的 280,980 B 项及 RSCE 资源里的同名副本，`dtb_size`/偏移需按新尺寸重算），再刷 `boot` 分区；**该重打包刷机流程未在实机验证**。
- 硬件前提（DTB 定义不能证明 PCB 已完成布线）：M.2 Key M 座子的 4 对 TX/RX 差分线 + 100 MHz 参考时钟 + 交流耦合电容必须连通；`PERST#` 接 `GPIO4_B6`；3.3 V 由 `vcc3v3_pcie30`（`GPIO3_A4` 使能、12 V 输入、5 ms 启动延时）供电，需确认 12 V→3.3 V 器件已贴且电流能力足够；仅支持 Key M NVMe（PCIe）SSD，不支持 SATA M.2。
- 上电验证：量座子 3.3 V、`PERST#` 释放、100 MHz 参考时钟；插盘后看 `dmesg | grep -iE "pcie|nvme"`、`ls /dev/block/nvme*`、`cat /proc/partitions`。
