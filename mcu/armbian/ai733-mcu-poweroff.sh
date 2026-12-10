#!/bin/sh
# AI733 MCU true poweroff (systemd-shutdown hook, Armbian/fnOS)
# Treat halt as poweroff too; reboot must never send the frame.
case "${1:-}" in
	poweroff|halt) ;;
	*) exit 0 ;;
esac

log() {
	printf '%s\n' "$1"
	printf '<4>%s\n' "$1" > /dev/kmsg 2>/dev/null || true
}

[ -e /dev/i2c-4 ] || { log 'AI733 MCU: /dev/i2c-4 not found'; exit 0; }

T=$(command -v i2ctransfer 2>/dev/null || true)
[ -n "$T" ] || T=/usr/sbin/i2ctransfer
[ -x "$T" ] || { log 'AI733 MCU: i2ctransfer not found'; exit 0; }

# systemd's final sync runs after shutdown hooks, so flush before the MCU cuts power
sync

# Park rotating disks first: cutting power to a spinning HDD triggers the
# emergency head retract (audible click). STANDBY IMMEDIATE unloads heads and
# stops the spindle while the interface stays alive, so the rail cut is silent.
HDPARM=$(command -v hdparm 2>/dev/null || true)
[ -n "$HDPARM" ] || { [ -x /usr/sbin/hdparm ] && HDPARM=/usr/sbin/hdparm; }
[ -n "$HDPARM" ] || { [ -x /sbin/hdparm ] && HDPARM=/sbin/hdparm; }
SMARTCTL=$(command -v smartctl 2>/dev/null || true)
[ -n "$SMARTCTL" ] || { [ -x /usr/sbin/smartctl ] && SMARTCTL=/usr/sbin/smartctl; }

if [ -z "$HDPARM" ] && [ -z "$SMARTCTL" ]; then
	log 'AI733 MCU: no hdparm/smartctl, HDD not parked'
fi

for d in /sys/block/sd*; do
	[ -e "$d/queue/rotational" ] || continue
	[ "$(cat "$d/queue/rotational" 2>/dev/null)" = "1" ] || continue
	dev="/dev/${d##*/}"

	if [ -n "$HDPARM" ]; then
		"$HDPARM" -y "$dev" >/dev/null 2>&1
		st=
		i=0
		while [ "$i" -lt 10 ]; do
			st=$("$HDPARM" -C "$dev" 2>/dev/null | sed -n 's/.*drive state is:[[:space:]]*//p')
			[ "$st" = "standby" ] && break
			sleep 1
			i=$((i+1))
		done
		log "AI733 MCU: $dev parked (${st:-unknown})"
	elif [ -n "$SMARTCTL" ]; then
		"$SMARTCTL" -s standby,now "$dev" >/dev/null 2>&1
		sleep 3
		log "AI733 MCU: $dev standby requested"
	fi
done

log 'AI733 MCU: sending poweroff frame on i2c-4'
"$T" -y 4 w7@0x40 0x01 0x00 0x00 0x00 0xff 0x00 0x00
sleep 1
