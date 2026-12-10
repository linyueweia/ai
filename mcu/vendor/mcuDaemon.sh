#!/bin/bash


#使能定时开关机命令

wakeup_file="/sys/class/rtc/rtc0/device/power/wakeup"
wakeup_value="enabled"

current_value=$(cat "$wakeup_file")
if [ -e "$wakeup_file" ]; then
	if [ "$current_value" != "$wakeup_value" ]; then
	  echo "Current wakeup value is $current_value, updating to $wakeup_value"
	  sudo echo "$wakeup_value" > "$wakeup_file"
	  echo "Wakeup value is already $wakeup_value"
	fi	
fi



# 设定要检测的文件名
mcu="/sys/devices/platform/misc_power_en/mcu"

controlExit=true
while [ "$controlExit" = true ]; do
	echo 0 > ${mcu}
	sleep 3
	echo 1 > ${mcu}
	sleep 3	
done
