# android/ — AI-733 原厂 Android 12 导出镜像（硬件全部事实提取）

来源：原厂导出的 `AI-733_Android_full_no_userdata_20261226.img`（`ExportImage.img` 改名，5,515,509,760 B，SHA-256 `ab0ff7796911f93b48314f79641e9d6897a06086ed36942e0b0d2cb0900800fe`），含保护性 MBR + GPT 及分区 1–16，**userdata 分区未导出**。

- 完整事实总表（548 行）：[`HARDWARE-FACTS.md`](HARDWARE-FACTS.md)
- 本目录只存**提取产物**（134 个文件，约 9.7 MB，镜像本体不入库）；所有二进制均按镜像偏移原样切出，校验见仓库根 `meta/SHA256SUMS`、`gpt.json`、`partitions/partitions.json`。

| 路径 | 内容 |
|---|---|
| `HARDWARE-FACTS.md` | 全部硬件事实（固件身份、引导链、GPT、boot/recovery、super、DTB 结构化、电源/GPIO/显示/音频/摄像头/无线/热管理/OPP、M.2/NVMe、根文件系统关键配置） |
| `gpt.json` / `gpt.txt` | GPT 17 项分区表（含 LBA、大小、实际内容摘要） |
| `partitions/partitions.json` | 各分区首/末非零字节、非零字节数、magic、SHA-256 |
| `u-boot/` | `idbloader.img`（302,554 B，5 份槽位取 slot0）、`idbloader-slot0-512KiB.bin`、内嵌 SPL DTB/DTS、`u-boot.itb`（FIT：uboot/atf-1/atf-2/atf-3/optee/fdt 全部切段）、`fit-structure.dts` |
| `dtbo/` | `overlay-0.dtb/.dts`（reboot-mode 覆盖层，379 B） |
| `dts/` | 三份 DTB 及 DTS：`ynh733`（出厂 ynh733）、`ynh732`、`rk-kernel-evb7`（RSCE 通用 EVB7），以及 `dtb-diff.md`（2,119 行差异）、`m2-nvme-enable.patch`（基于 ynh733 开启 M.2 的 3 行改动） |
| `boot/` | boot/recovery 头解析 JSON、ramdisk 文件清单（13 / 653 项）、`recovery-dtbo.dtb`、RSCE 资源 5 件（`resources/`） |
| `super/` | `lp-parts.json`（7 个动态分区 extents） |
| `filelists/` | 7 个逻辑分区完整文件清单（system 3,042 / system_ext 67 / product 370 / vendor 1,478 / odm 50 / vendor_dlkm 16 / odm_dlkm 4） |
| `rootfs/` | 从 super/product/odm 提取的关键配置：各 build.prop、ramdisk 外的 `vendor/etc`（fstab、init rc、wifi/bt/display/camera/vintf、固件符号链接清单）、`system/etc`（产测 JSON、屏参、混音器、模块表等）、`vendor_dlkm/lib-modules` 索引、`vendor/firmware/fw_rk1608_ov2718_1frame.rkl` |
| `tools/` | 生成以上全部产物的 Python 脚本（GPT/ext4/LP/FIT/boot/RSCE/DTB 解析器） |

> DTB 是整机硬件事实基线：WiFi `ap6398s`（SDIO，GPIO4_C2 复位、GPIO0_B2 唤醒）、BT UART9 `/dev/ttyS9`、双摄 GC2053/GC2093、DSI/HDMI/DP/VBYONE + GM8775 LVDS 桥、ES8388 音频、RK806 + 2×RK8602 + RK8603 供电、MCU S105（I²C4 0x40）、PCIe Gen2 ×2（RTL8168）+ SATA combphy0。
