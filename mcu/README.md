# AI733 的 MCU 子系统

这块板（`ai733,rk3588`）不是普通的 RK3588 盒子 —— 它有一颗**独立 MCU** 掌管整机电源，
挂在 **i2c4 / 地址 0x40**，compatible `innohi,mcu_s105`。

分两半提取：**厂商 Debian（原厂正解，本仓配置基准）** 与 **Armbian（第三方移植，仅作参考实现）**。
两边用的是**两套互不兼容的断电机制**，这一点是理解整块板的关键。

---

## 一、硬件事实（两侧 DTS 交叉确认）

| 项目 | 值 | 依据 |
|---|---|---|
| 总线 | `i2c@feac0000` = i2c4，50 kHz | 两侧 DTS 一致 |
| 引脚 | `i2c4m3-xfer` → **GPIO1_A3 / GPIO1_A2** | `armbian/dts/rk3588-ai-733.dts` pinctrl |
| MCU 地址 | `0x40` | 两侧 DTS 一致 |
| 驱动 compatible | `innohi,mcu_s105` | 两侧 DTS 一致 |
| 看门狗超时 | **60 秒**（`wdt_timeout = 0x3c`） | 仅厂商 DTS |
| 看门狗自动启动 | 是（`wdt_auto = 0x01`） | 仅厂商 DTS |
| 红外电源键码 | `20df 0b` / `cc1d 00` / `ff 0f`（NEC，`0x20df` 是常见 NEC 地址） | 仅厂商 DTS |
| 断电命令帧 | `w7@0x40 01 00 00 00 ff 00 00` | `armbian/ai733-mcu-poweroff.sh` |

---

## 二、两套机制，别混用

### 厂商 Debian：看门狗喂狗（`vendor/`）

```
mcuDaemon.sh  ──每 3 秒──> echo 0 > /sys/devices/platform/misc_power_en/mcu
              ──再 3 秒─> echo 1 > /sys/devices/platform/misc_power_en/mcu
```

- 每 6 秒一个完整喂狗周期，配合 60 秒超时 = **连续 10 次没喂就断电**
- 顺便把 `/sys/class/rtc/rtc0/device/power/wakeup` 打开，**定时开关机**依赖 MCU 里的 RTC
- 由 `mcu.service` 拉起（`ExecStart=/usr/bin/mcuDaemon.sh`，root）

这是**被动兜底**型：主机正常跑就一直喂；主机死机/崩溃，MCU 自己下手断电。

> ⚠️ 注意 `mcuDaemon.sh` 是**死循环脚本**，一旦 daemon 被 kill 或者脚本本身出错，
> 60 秒后整机直接被断电。厂商这种做法等于把「系统是否活着」完全押在一个 bash 循环上。

### Armbian：关机时主动发 i2c 帧（`armbian/`）

```
systemd-shutdown hook ──> ai733-mcu-poweroff.sh poweroff|halt
                          1) sync
                          2) 遍历 /sys/block/sd* 中 rotational=1 的盘，hdparm -y 驻停磁头
                             （等 "standby" 最长 10 秒；没 hdparm 就 smartctl -s standby,now）
                          3) i2ctransfer -y 4 w7@0x40 01 00 00 00 ff 00 00
                          4) sleep 1
```

这是**主动通知**型：只在关机/停机时发一帧，让 MCU 断轨；
`reboot` 明确不触发（脚本开头 `case` 拦掉）。

**为什么先驻停硬盘**：脚本注释写明 —— 直接断电会让旋转盘触发紧急磁头回收，
能听到明显的「咔哒」声。`STANDBY IMMEDIATE` 先卸磁头停主轴，再断轨就是静音的。
**这说明本板标配旋转 HDD（或至少设计上支持）。**

---

## 三、库里有什么

```
mcu/
├── README.md                      本文件
├── armbian/
│   └── ai733-mcu-poweroff.sh      Armbian 侧：i2c 断电帧 + 硬盘驻停（1984 B，原样）
├── vendor/
│   ├── mcu.service                原厂 unit（269 B，原样）
│   └── mcuDaemon.sh               原厂看门狗喂狗 + RTC 唤醒（608 B，原样）
└── dts/
    ├── armbian-i2c4-mcu.dts       本板 DTS 的 i2c4 + mcu_s105 片段（含引脚注释）
    ├── vendor-mcu-s105.dts        厂商 MCU 节点全属性（ir_pwr_code / wdt_*）
    └── vendor-gpio-innohi.dts     厂商 gpio-innohi 15 个子节点 + phandle 反查表
```

三个脚本/unit 都是**从镜像里原样取出的字节**，未做任何修改（保持 LF，已核对）。

---

## 四、实测：Armbian 侧这个脚本目前是「孤儿」

在 Armbian 映像 rootfs 里查过：

| 检查项 | 结果 |
|---|---|
| `/usr/lib/systemd/system-shutdown/` | **目录不存在** |
| `/etc/systemd/system-shutdown/` | **目录不存在** |
| `/etc/systemd/system/shutdown.target.wants/` | 只有 `fake-hwclock-save.service` |
| `/etc/systemd/system/` 下 mcu/ai733 相关 unit | **无** |
| `innohi` / `s105` 驱动 `.ko` | **不存在** |

也就是说：**Armbian 映像把脚本放在 `/boot` 里，但没有任何东西调用它。**
开机后断电仍然是硬断，脚本等于没生效。

厂商侧同样要留意：`mcu.service` 在 `multi-user.target.wants` 里**没有** enable 链接，
是否由 `default.target` 或 `/etc/init.d/init.sh` 拉起，需要在实机上
`systemctl is-enabled mcu` / `systemctl status mcu` 确认，不能只凭文件存在判断。

---

## 五、待补项（Armbian 要向厂商 DTS 看齐）

`mcu_s105@40` 节点在 Armbian 树里只有 `reg` + `mcu,system-power-controller`，
**板级契约全缺**：

```diff
  mcu_s105@40 {
      compatible = "innohi,mcu_s105";
      reg = <0x40>;
+     ir_pwr_code0 = <0x20df 0x0b>;
+     ir_pwr_code1 = <0xcc1d 0x00>;
+     ir_pwr_code2 = <0xff 0x0f>;
+     wdt_timeout  = <0x3c>;
+     wdt_auto     = <0x01>;
      mcu,system-power-controller;
  };
```

另外**整个 `gpio-innohi` 节点在 Armbian 树里不存在**（详见 `dts/vendor-gpio-innohi.dts`），
影响面比 MCU 本身更大：外部 3V3/12V/5V 轨、双色 LED、USB_1/2/3 供电、
扩展串口供电、USB 网卡供电、VBO 屏复位、GPIO1~4 全部失控。

还缺两个驱动支撑，需要在 Armbian 内核侧确认：

1. `innohi,mcu_s105` 绑定（vendor 内核里有，Armbian vendor-6.1 里未见 .ko，可能内置或未编）
2. `gpio-innohi` 绑定
3. `misc_power_en` 平台设备（`mcuDaemon.sh` 依赖的 `/sys/devices/platform/misc_power_en/mcu`）

> **风险提示**：不要直接把 `mcuDaemon.sh` 搬进 Armbian。没有 `misc_power_en` 驱动时
> `echo 0 > /sys/devices/platform/misc_power_en/mcu` 会失败，但脚本是死循环，
> 会一直刷错；若驱动存在而行为不同，可能触发意外断电。
> Armbian 侧应继续用 `ai733-mcu-poweroff.sh` 这种「只在关机时动一次」的方式，
> 但**必须先补上 systemd-shutdown hook 挂载点**。

---

## 六、下一步（如果要让 Armbian 的 MCU 真正可用）

1. 把 `ai733-mcu-poweroff.sh` 放到 `/usr/lib/systemd/system-shutdown/`（systemd 关机末段执行，
   参数即 `poweroff`/`reboot`/`halt`，与脚本的 `case` 完全对应），或写一个
   `Type=oneshot` + `RemainAfterExit` 的 unit 挂 `shutdown.target`。
2. 实机验证 `i2cdetect -y 4` 能看到 `0x40`，再手动跑一次脚本确认 MCU 真断电。
3. 把 `ir_pwr_code*` / `wdt_*` 与 `gpio-innohi` 补进 `rk3588-ai-733.dts`，
   并解决 `innohi,mcu_s105` / `gpio-innohi` / `misc_power_en` 三个绑定。
4. 若要用原厂那种看门狗兜底，先在实机上确认 `/sys/devices/platform/misc_power_en/` 存在。
