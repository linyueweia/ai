# 以原厂 Debian 为基准

> **定位：`vendor/dts/boot-fdt.dtb`（原厂 Debian 的 boot 分区板级设备树）是本仓的设备树基准。**
> Armbian 的 `rk3588-ai-733.dts` 是第三方移植的最小可用版本，只能当「主线化参考」，不能当权威。

## 0. 为什么原厂为准

| 依据 | 说明 |
|---|---|
| 出处 | 原厂 Debian 11 是这块板的**出厂固件**，跑在真实出货硬件上 |
| 完整性 | 原厂比 Armbian 多 **151 个板级节点**（见第 2 节），Armbian 缺的正是这块板真正的定制 |
| 一致性 | 原厂三份 dtb 之间只差 4~5 个节点，且全是运行期注入 —— 配置高度稳定 |
| 反面证据 | Armbian 的 U-Boot 控制 dtb 自报 `fdt-rockchip/rk3588-rock-5-itx`，`armbianEnv.txt` 里 `overlay_prefix=rock-5-itx`，本质是拿 Radxa Rock 5 ITX 套过来的 |

**关于 `compatible` 的误读**：原厂 dtb 的 `compatible` 是 `rockchip,rk3588-evb7-lp4-v10`（沿用 RK 模板没改），
Armbian 是 `ai733,rk3588`。但 **compatible 字符串不等于配置权威** —— 原厂在 EVB7 模板上补齐了
`gpio-innohi`、`mcu_s105`、双 DSI 面板、LVDS 桥、触摸、ADC 按键、红外等全部板级定制；
Armbian 只改了 compatible 名字，板级节点反而少 151 个。**名字是 Armbian 的，配置是原厂的。**

## 1. 原厂三份 dtb 的一致性

| | vendor-boot-FIT（基准） | vendor-original | vendor-current |
|---|---|---|---|
| 节点 | 1578 | 1581（+4） | 1582（+5） |
| 差异 | — | `/chosen`、`serial-number`、`/memory` 等运行期注入 | 同上 |

三份互为印证，可以放心采用 `boot-fdt.dtb` 作基准；`current` 只是多了 U-Boot 运行期填的字段。

## 2. Armbian 相对原厂缺的 151 个节点（按功能）

### 2.1 电源域与 GPIO 扩展 —— **最严重**

`/gpio-innohi` 整棵子树（16 个节点），15 个受控点：

| 控制点 | GPIO | 作用 |
|---|---|---|
| `ext_3V3` | GPIO2_C3 | 外部 3.3V 输出使能 |
| `ext_5V` | GPIO2_C0 | 外部 5V 输出使能 |
| `ext_12V` | GPIO2_B7 | 外部 12V 输出使能 |
| `ext_uart_pwr` | GPIO4_C3 | 扩展串口供电 |
| `led_y` / `led_b` | GPIO0_C5 / GPIO2_B6 | 面板双色灯（原厂带 `boot-value` 闪烁语义）|
| `usb20_host_pwren1/2` | GPIO0_C4 / GPIO3_B7 | USB_1 / USB_2 口供电 |
| `usb30_host_pwren` | GPIO4_B0 | USB_3 口供电 |
| `usb_net_module_power` | GPIO3_A4 | USB 网卡模块供电 |
| `vbyone_reset` | GPIO4_C1 | VBO 屏复位（delay 50）|
| `GPIO1~4` | GPIO4_C0 / GPIO4_B7 / GPIO1_A0 / GPIO1_A1 | 对外扩展 IO |

**后果**：全部外部供电轨、指示灯、三路 USB 口供电、屏复位失去控制。这不是「少几个灯」，
而是**整机对外供电能力没人管**。

### 2.2 显示子系统（47 个节点）

| 组 | 数量 | 内容 |
|---|---|---|
| LCD 参数表 `/lcd_param` | 18 | `lcd_type_1`~`lcd_type_10` 十种屏参 + `mipi0` / `lcd0` / `lcd1` / `dsi0_to_lvds` / `vbyone_to_hdmi0` / `hdmi0_to_hdmi1` / `bridge_null`。**这是原厂的屏适配菜单**，选屏靠它 |
| DSI 面板 ×2 | 16 | `dsi@fde20000` / `dsi@fde30000` 各挂 `simple-panel-dsi` + 时序 + ports |
| eDP 面板 | 5 | `panel-edp0` + 时序 |
| 背光 ×3 | 3 | `backlight0/1/2`（`pwm-backlight`）|
| HDMI PHY ×2 | 4 | `hdmiphy@fed60000` / `fed70000`（节点在，但原厂 status=disabled）|
| LVDS 桥 | 1 | `gm8775@2c`（i2c@feca0000）|

### 2.3 输入（6 个节点）

- **ADC 按键 5 个**：`adc-keys` + `menu-key` / `back-key` / `vol-up-key` / `vol-down-key`
- **触摸**：`gt9xx@14`（`goodix,gt9xx`，挂 i2c@feaa0000）

### 2.4 音频（13 个节点）

`bt-sco`（`delta,dfbmcs320`）、`bt-sound`、`dp0-sound`、`dp1-sound`、`hdmi0-sound`、
`spdif-tx0-sound` / `spdif-tx1-sound`（各带 codec/cpu 子节点）、`spdif-tx0-dc` / `spdif-tx1-dc`。

### 2.5 供电与 PHY

| 组 | 数量 | 内容 |
|---|---|---|
| PCIe 供电 | 4 | `pcie20-avdd0v85` / `pcie20-avdd1v8` / `pcie30-avdd0v75` / `pcie30-avdd1v8` |
| 其他稳压器 | 8 | `vcc3v3-pcie30`、`vcc5v0-usb`、`vcc5v0-usbdcin`、`vcc-3v3-sd-s0-regulator`、`vcc-mipicsi0/1`、`vcc-mipidcphy0`、`vcc3v3-lcd0-n` |
| 以太网 PHY | 1 | `ethernet@fe1c0000/mdio/phy@1` |

### 2.6 Pinmux（约 29 个节点）

| 组 | 内容 |
|---|---|
| `own_gpio` | `own-gpio-pins`（`gpio-innohi` 的 pinctrl 依赖）|
| `cam` | `mipicsi0-pwr` / `mipicsi1-pwr` / `mipidcphy0-pwr` |
| `lcd` | `lcd-rst-gpio` |
| `touch` | `touch-gpio` |
| `vga` | `vga-hpdin-l` |
| `hdmi` | `hdmim1-rx` / `hdmim1-rx-cec`（HDMI 输入）|
| `i2c0` | `i2c0_gpio` |
| `pcf8563` | `pcf8563-int`（RTC 中断）|
| RK806 PMIC | 15 个：`dvs1/dvs2/dvs3` × `null`/`pwrdn`/`rst`/`slp`/`dvs`/`gpio` |

### 2.7 其他

- **红外接收**：`pwm@fd8b0030` 的 `ir_key1` 子节点（该控制器原厂 compatible 是 `rockchip,remotectl-pwm`）
- **PVTM ×5**：`bigcore0` / `bigcore1` / `litcore` / `npu` / `gpu`（各带子节点，共 10）
- **保留内存**：`drm-logo`（开机 logo）、`drm-cubic-lut`、`vendor-storage-rm`
- **`rk-headset`**、**`vendor-storage`**、**`chosen`**、`rkcif-mipi-lvds5-sditf-vir2/vir3`、`test-power`

## 3. status 差异（30 处，以原厂为准）

原厂的开关状态反映真实设备形态 —— **它是一台无屏/带屏都支持的工控网关，不是媒体盒子**。

> 读表注意：下表的 `—` 表示**该节点没有 `status` 属性**（即默认启用），并非节点不存在。
> 能进入 status 比较的节点两侧一定都存在。

| 功能 | 原厂 | Armbian | 含义 |
|---|---|---|---|
| `can@fea60000` | **okay** | disabled | 原厂**启用 CAN**（工控/车规接口）|
| `i2c@feaa0000` | **okay** | disabled | 触摸 gt9xx 挂这里，必须开 |
| `pwm@fd8b0030` | **okay**（`remotectl-pwm`）| disabled | 红外接收 |
| `pwm-fan` | **okay** | —（无 status，默认启用）| 两边都有节点，但原厂另有 `rockchip,temp-trips` |
| `serial@fd890000` / `feb40000/600000/700000/800000/a0000/b00000` | **okay**（7 路）| disabled | 多路串口是主力接口 |
| `usbhost3_0` + `usb@fcd00000` | **okay** | disabled | USB3 主机口 |
| `pwm@febe0000/0020/0030` | **okay** | disabled | 三路 PWM 输出 |
| `hdmi@fdea0000` / `phy@fed60000` / `phy@fed70000` | **disabled** | okay | **原厂默认关 HDMI** |
| `spdif-tx@fddb0000/8000` / `fe4f0000` | **disabled** | okay | 原厂关 S/PDIF |
| `av1d@fdc70000` | **disabled** | okay | 原厂关 AV1 解码 |
| `serial@feb90000` | disabled | okay | 唯一反向的一路串口 |

## 4. 属性级缺失（节点在、属性没抄全）

### 4.1 `mcu_s105@40`

```diff
  mcu_s105@40 {
      compatible = "innohi,mcu_s105";
      reg = <0x40>;
+     ir_pwr_code0 = <0x20df 0x0b>;   红外电源键（NEC，0x20df 为常见 NEC 地址）
+     ir_pwr_code1 = <0xcc1d 0x00>;
+     ir_pwr_code2 = <0xff 0x0f>;
+     wdt_timeout  = <0x3c>;          看门狗 60 秒
+     wdt_auto     = <0x01>;          上电自动启动看门狗
      mcu,system-power-controller;
  };
```

### 4.2 `pwm-fan`

两边都有 `pwm-fan` 节点（都挂 `pwm@fd8b0010`，20 kHz，周期 `0xc350`，档位 `0/50/100/150/200/255`）。
原厂额外带 `rockchip,temp-trips = <50000 55000 60000 65000 70000>`（vendor 6.1 私有扩展，主线不认），
Armbian 未写这组 trip 点，**温控曲线以原厂为准**。

### 4.3 `/` 根节点

原厂 `compatible` 是 EVB7（未改），Armbian 是 `ai733,rk3588`。
另有 6 处 compatible 差异（`gpu` 用 mali-bifrost 而非 valhall、`es8388` 带 `everest,` 前缀等），
以原厂为准。

## 5. 结论

1. **配置基准 = `vendor/dts/boot-fdt.dtb`**，任何移植都应以此为对照系。
2. Armbian 那份的价值在于：它是**主线内核可用的最小实现**，能启动、能跑，但板级能力大幅缩水。
   做主线化移植时，应当**把原厂的 151 个节点逐组搬过去**，而不是反过来拿 Armbian 当标准。
3. 优先级建议：`gpio-innohi`（供电）→ `mcu_s105` 属性 → `i2c@feaa0000` + `gt9xx` → CAN / 串口 → 显示。
   前两组不修，整机对外供电和断电控制都是失控状态。
