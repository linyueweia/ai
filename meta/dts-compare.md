# 设备树对比

基准：**vendor-boot-FIT**（`vendor/dts/boot-fdt.dtb`）

| 项 | vendor-boot-FIT | armbian | vendor-original | vendor-current |
|---|---|---|---|---|
| 节点总数 | 1578 | 1569 | 1581 | 1582 |
| 独有节点 | — | 142 | 4 | 5 |
| 缺失节点 | — | 151 | 1 | 1 |
| model | Rockchip RK3588 EVB7 LP4 V10 Board | AI733 RK3588 Board | Rockchip RK3588 EVB7 LP4 V10 Board | Rockchip RK3588 EVB7 LP4 V10 Board |

## vendor-boot-FIT vs armbian

### 只在 armbian 里有的节点（142）

- `/cluster0-opp-table/opp-b-1008000000`  —
- `/cluster0-opp-table/opp-b-1200000000`  —
- `/cluster0-opp-table/opp-b-1416000000`  —
- `/cluster0-opp-table/opp-b-1608000000`  —
- `/cluster0-opp-table/opp-b-408000000`  —
- `/cluster0-opp-table/opp-b-600000000`  —
- `/cluster0-opp-table/opp-b-816000000`  —
- `/cluster1-opp-table/opp-b-1008000000`  —
- `/cluster1-opp-table/opp-b-1200000000`  —
- `/cluster1-opp-table/opp-b-1416000000`  —
- `/cluster1-opp-table/opp-b-1608000000`  —
- `/cluster1-opp-table/opp-b-1800000000`  —
- `/cluster1-opp-table/opp-b-2016000000`  —
- `/cluster1-opp-table/opp-b-408000000`  —
- `/cluster1-opp-table/opp-b-600000000`  —
- `/cluster1-opp-table/opp-b-816000000`  —
- `/cluster2-opp-table/opp-b-1008000000`  —
- `/cluster2-opp-table/opp-b-1200000000`  —
- `/cluster2-opp-table/opp-b-1416000000`  —
- `/cluster2-opp-table/opp-b-1608000000`  —
- `/cluster2-opp-table/opp-b-1800000000`  —
- `/cluster2-opp-table/opp-b-2016000000`  —
- `/cluster2-opp-table/opp-b-408000000`  —
- `/cluster2-opp-table/opp-b-600000000`  —
- `/cluster2-opp-table/opp-b-816000000`  —
- `/dmc-opp-table/opp-b-1848000000`  —
- `/dmcdbg`  rockchip,rk3588-dmcdbg
- `/gpio-leds`  gpio-leds
- `/gpio-leds/led-green`  —
- `/gpio-leds/led-red`  —
- `/gpu-opp-table/opp-b-300000000`  —
- `/gpu-opp-table/opp-b-400000000`  —
- `/gpu-opp-table/opp-b-500000000`  —
- `/gpu-opp-table/opp-b-600000000`  —
- `/gpu-opp-table/opp-b-700000000`  —
- `/gpu-opp-table/opp-b-800000000`  —
- `/gpu-opp-table/opp-b-950000000`  —
- `/gpu-panthor@fb000000`  72 6f 63 6b 63 68 69 70 2c 72 6b 33…
- `/gpu-panthor@fb000000/opp-table`  operating-points-v2
- `/gpu-panthor@fb000000/opp-table/opp-1000000000`  —
- `/gpu-panthor@fb000000/opp-table/opp-200000000`  —
- `/gpu-panthor@fb000000/opp-table/opp-300000000`  —
- `/gpu-panthor@fb000000/opp-table/opp-400000000`  —
- `/gpu-panthor@fb000000/opp-table/opp-500000000`  —
- `/gpu-panthor@fb000000/opp-table/opp-600000000`  —
- `/gpu-panthor@fb000000/opp-table/opp-700000000`  —
- `/gpu-panthor@fb000000/opp-table/opp-800000000`  —
- `/gpu-panthor@fb000000/opp-table/opp-900000000`  —
- `/hdmiin-dummy-codec`  rockchip,dummy-codec
- `/npu-opp-table/opp-b-300000000`  —
- `/npu-opp-table/opp-b-400000000`  —
- `/npu-opp-table/opp-b-500000000`  —
- `/npu-opp-table/opp-b-600000000`  —
- `/npu-opp-table/opp-b-700000000`  —
- `/npu-opp-table/opp-b-800000000`  —
- `/npu-opp-table/opp-b-950000000`  —
- `/otp@fecc0000/customer-demand@22`  —
- `/pinctrl/dp`  —
- `/pinctrl/dp/dp1-hpd`  —
- `/pinctrl/gpio@fd8a0000/usb-pwren1-hog`  —
- `/pinctrl/gpio@fec30000/ext-12v-hog`  —
- `/pinctrl/gpio@fec30000/ext-3v3-hog`  —
- `/pinctrl/gpio@fec30000/ext-5v-hog`  —
- `/pinctrl/gpio@fec40000/usb-m2-pwr-hog`  —
- `/pinctrl/gpio@fec50000/usb3-pwren-hog`  —
- `/pinctrl/gpio@fec50000/usb5v-master-hog`  —
- `/pinctrl/sata/sata-pwr-en`  —
- `/qos@fdf3a000`  syscon
- `/qos@fdf3a200`  syscon
- `/reserved-memory/drm-cubic-lut@0`  rockchip,drm-cubic-lut
- `/reserved-memory/drm-logo@0`  rockchip,drm-logo
- `/rkvtunnel`  rockchip,video-tunnel
- `/shaping@fdf35088`  syscon
- `/shaping@fdf35288`  syscon
- `/shaping@fdf35488`  syscon
- `/shaping@fdf35688`  syscon
- `/shaping@fdf36088`  syscon
- `/shaping@fdf39088`  syscon
- `/shaping@fdf3a088`  syscon
- `/shaping@fdf3a288`  syscon
- … 其余 62 个省略

### 只在 vendor-boot-FIT 里有的节点（151）

- `/adc-keys`  adc-keys
- `/adc-keys/back-key`  —
- `/adc-keys/menu-key`  —
- `/adc-keys/vol-down-key`  —
- `/adc-keys/vol-up-key`  —
- `/backlight0`  pwm-backlight
- `/backlight1`  pwm-backlight
- `/backlight2`  pwm-backlight
- `/bt-sco`  delta,dfbmcs320
- `/bt-sound`  simple-audio-card
- `/bt-sound/simple-audio-card,codec`  —
- `/bt-sound/simple-audio-card,cpu`  —
- `/chosen`  —
- `/dp0-sound`  rockchip,hdmi
- `/dp1-sound`  rockchip,hdmi
- `/dsi@fde20000/panel@0`  simple-panel-dsi
- `/dsi@fde20000/panel@0/display-timings`  —
- `/dsi@fde20000/panel@0/display-timings/timing0`  —
- `/dsi@fde20000/panel@0/ports`  —
- `/dsi@fde20000/panel@0/ports/port@0`  —
- `/dsi@fde20000/panel@0/ports/port@0/endpoint`  —
- `/dsi@fde20000/ports/port@1`  —
- `/dsi@fde20000/ports/port@1/endpoint`  —
- `/dsi@fde30000/panel@0`  simple-panel-dsi
- `/dsi@fde30000/panel@0/display-timings`  —
- `/dsi@fde30000/panel@0/display-timings/timing0`  —
- `/dsi@fde30000/panel@0/ports`  —
- `/dsi@fde30000/panel@0/ports/port@0`  —
- `/dsi@fde30000/panel@0/ports/port@0/endpoint`  —
- `/dsi@fde30000/ports/port@1`  —
- `/dsi@fde30000/ports/port@1/endpoint`  —
- `/ethernet@fe1c0000/mdio/phy@1`  ethernet-phy-ieee802.3-c22
- `/gpio-innohi`  gpio-innohi
- `/gpio-innohi/GPIO1`  —
- `/gpio-innohi/GPIO2`  —
- `/gpio-innohi/GPIO3`  —
- `/gpio-innohi/GPIO4`  —
- `/gpio-innohi/ext_12V`  —
- `/gpio-innohi/ext_3V3`  —
- `/gpio-innohi/ext_5V`  —
- `/gpio-innohi/ext_uart_pwr`  —
- `/gpio-innohi/led_b`  —
- `/gpio-innohi/led_y`  —
- `/gpio-innohi/usb20_host_pwren1`  —
- `/gpio-innohi/usb20_host_pwren2`  —
- `/gpio-innohi/usb30_host_pwren`  —
- `/gpio-innohi/usb_net_module_power`  —
- `/gpio-innohi/vbyone_reset`  —
- `/hdmi0-sound`  rockchip,hdmi
- `/hdmiphy@fed60000`  rockchip,rk3588-hdptx-phy-hdmi
- `/hdmiphy@fed60000/clk-port`  —
- `/hdmiphy@fed70000`  rockchip,rk3588-hdptx-phy-hdmi
- `/hdmiphy@fed70000/clk-port`  —
- `/i2c@feaa0000/gt9xx@14`  goodix,gt9xx
- `/i2c@feca0000/gm8775@2c`  gm8775
- `/lcd_param`  —
- `/lcd_param/bridge_null`  —
- `/lcd_param/dsi0_to_lvds`  —
- `/lcd_param/hdmi0_to_hdmi1`  —
- `/lcd_param/lcd0`  —
- `/lcd_param/lcd1`  —
- `/lcd_param/lcd_type_1`  —
- `/lcd_param/lcd_type_10`  —
- `/lcd_param/lcd_type_2`  —
- `/lcd_param/lcd_type_3`  —
- `/lcd_param/lcd_type_4`  —
- `/lcd_param/lcd_type_5`  —
- `/lcd_param/lcd_type_6`  —
- `/lcd_param/lcd_type_7`  —
- `/lcd_param/lcd_type_8`  —
- `/lcd_param/lcd_type_9`  —
- `/lcd_param/mipi0`  —
- `/lcd_param/vbyone_to_hdmi0`  —
- `/panel-edp0`  simple-panel
- `/panel-edp0/display-timings`  —
- `/panel-edp0/display-timings/timing0`  —
- `/panel-edp0/port`  —
- `/panel-edp0/port/endpoint`  —
- `/pcie20-avdd0v85`  regulator-fixed
- `/pcie20-avdd1v8`  regulator-fixed
- … 其余 71 个省略

### status 不同（30）

| 节点 | vendor-boot-FIT | armbian |
|---|---|---|
| `/av1d@fdc70000` | disabled | okay |
| `/can@fea60000` | okay | disabled |
| `/dp@fde50000/ports/port@0/endpoint@0` | disabled | okay |
| `/dp@fde60000/ports/port@0/endpoint@2` | disabled | okay |
| `/ethernet@fe1c0000/mdio` | disabled | — |
| `/hdmi@fdea0000` | disabled | okay |
| `/hdmi@fdea0000/ports/port@0/endpoint@1` | disabled | okay |
| `/hdmiin-sound` | — | okay |
| `/i2c@feaa0000` | okay | disabled |
| `/mipi-dcphy-dummy` | okay | — |
| `/phy@fed60000` | disabled | okay |
| `/phy@fed70000` | disabled | okay |
| `/pwm-fan` | okay | — |
| `/pwm@fd8b0030` | okay | disabled |
| `/pwm@febe0000` | okay | disabled |
| `/pwm@febe0020` | okay | disabled |
| `/pwm@febe0030` | okay | disabled |
| `/serial@fd890000` | okay | disabled |
| `/serial@feb40000` | okay | disabled |
| `/serial@feb60000` | okay | disabled |
| `/serial@feb70000` | okay | disabled |
| `/serial@feb80000` | okay | disabled |
| `/serial@feb90000` | disabled | okay |
| `/serial@feba0000` | okay | disabled |
| `/serial@febb0000` | okay | disabled |
| `/spdif-tx@fddb0000` | disabled | okay |
| `/spdif-tx@fddb8000` | disabled | okay |
| `/spdif-tx@fe4f0000` | disabled | okay |
| `/usbhost3_0` | okay | disabled |
| `/usbhost3_0/usb@fcd00000` | okay | disabled |

### compatible 不同（7）

| 节点 | vendor-boot-FIT | armbian |
|---|---|---|
| `/` | 72 6f 63 6b 63 68 69 70 2c 72 6b 33… | 61 69 37 33 33 2c 72 6b 33 35 38 38… |
| `/gpu@fb000000` | arm,mali-bifrost | arm,mali-valhall |
| `/i2c@fec90000/es8388@11` | 65 76 65 72 65 73 74 2c 65 73 38 33… | everest,es8388 |
| `/iommu@fdca0000` | rockchip,iommu-av1 | rockchip,iommu-av1d |
| `/pwm@fd8b0030` | rockchip,remotectl-pwm | 72 6f 63 6b 63 68 69 70 2c 72 6b 33… |
| `/usb@fc840000` | generic-ohci | 72 6f 63 6b 63 68 69 70 2c 72 6b 33… |
| `/usb@fc8c0000` | generic-ohci | 72 6f 63 6b 63 68 69 70 2c 72 6b 33… |

## vendor-boot-FIT vs vendor-original

### 只在 vendor-original 里有的节点（4）

- `/gpio-innohi/EXT_IO1`  —
- `/gpio-innohi/EXT_IO2`  —
- `/gpio-innohi/EXT_IO3`  —
- `/gpio-innohi/EXT_IO4`  —

### 只在 vendor-boot-FIT 里有的节点（1）

- `/gpio-innohi/GPIO4`  —

### status 不同（2）

| 节点 | vendor-boot-FIT | vendor-original |
|---|---|---|
| `/i2c@feaa0000` | okay | disabled |
| `/serial@feb90000` | disabled | okay |

## vendor-boot-FIT vs vendor-current

### 只在 vendor-current 里有的节点（5）

- `/gpio-innohi/EXT_IO1`  —
- `/gpio-innohi/EXT_IO2`  —
- `/gpio-innohi/EXT_IO3`  —
- `/gpio-innohi/EXT_IO4`  —
- `/memory`  —

### 只在 vendor-boot-FIT 里有的节点（1）

- `/gpio-innohi/GPIO4`  —

### status 不同（5）

| 节点 | vendor-boot-FIT | vendor-current |
|---|---|---|
| `/display-subsystem/route/route-hdmi1` | disabled | okay |
| `/hdmi@fdea0000` | disabled | okay |
| `/hdmi@fdea0000/ports/port@0/endpoint@1` | disabled | okay |
| `/i2c@feaa0000` | okay | disabled |
| `/serial@feb90000` | disabled | okay |

### reg 不同（2，仅列前 25）

| 节点 | vendor-boot-FIT | vendor-current |
|---|---|---|
| `/reserved-memory/drm-logo@00000000` | 00 00 00 00 00 00 00 00 00 00 00 00… | 00 00 00 00 ed f0 00 00 00 00 00 00… |
| `/reserved-memory/vendor-storage-rm@00000000` | 00 00 00 00 00 00 00 00 00 00 00 00… | 00 00 00 00 ec 0e b0 00 00 00 00 00… |

