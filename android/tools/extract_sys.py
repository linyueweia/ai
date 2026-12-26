# -*- coding: utf-8 -*-
import sys, json, os
sys.path.insert(0, 'tools'); import ext4_reader as E
IMG = r'AI-733_Android_full_no_userdata_20261226.img'
parts = {p['name']: p for p in json.load(open('raw/super_lp_parts.json'))}
ex = {}
def get_ex(n):
    if n not in ex:
        base = 0x42400000 + parts[n]['extents'][0][2] * 512
        ex[n] = E.Ext4(IMG, base)
    return ex[n]
jobs = {
 'system': ['/system/build.prop', '/system/etc/factory_test_config_ynh732.json', '/system/etc/factory_test_config_ynh733.json', '/system/etc/innohi_common_modules.xml', '/system/etc/lcd_mipi_param.txt', '/system/etc/lcd_param_rk3588.txt', '/system/etc/tp_gt911_param.txt', '/system/etc/mixer_paths.xml', '/system/etc/rt_audio_config.xml', '/system/etc/rt_video_config.xml', '/system/etc/ueventd.rc', '/system/etc/hosts', '/system/etc/operator_table'],
 'product': ['/etc/build.prop'],
 'system_ext': ['/etc/build.prop', '/etc/vintf/manifest.xml'],
 'vendor': ['/etc/cfg_rockchip_default.xml', '/etc/package_uimode_config.xml', '/etc/rockchip_forbid_packages.xml', '/etc/firmware/AP6275P_NVRAM_V1.1_20200702.txt', '/etc/firmware/nvram_AP6275P.txt', '/etc/firmware/nvram_ap6398s.txt', '/etc/firmware/BT_Firmware.mk', '/firmware/fw_rk1608_ov2718_1frame.rkl'],
}
for n, paths in jobs.items():
    e = get_ex(n); outdir = 'out/android/' + n
    for p in paths:
        ino = e.resolve(p)
        if ino is None:
            print('MISS', n, p); continue
        data = e.read_file(ino)
        dst = outdir + p
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(data)
        print('got', n, p, len(data))
# file lists (partition, path, bytes) for repo
os.makedirs('raw/lists', exist_ok=True)
for n in ['system', 'system_ext', 'product', 'vendor', 'odm', 'vendor_dlkm', 'odm_dlkm']:
    fl = json.load(open('raw/fs/%s.files.json' % n))
    fl.sort()
    with open('raw/lists/%s-files.txt' % n, 'w', encoding='utf-8') as f:
        for p, s in fl:
            f.write('%10d  %s\n' % (s, p))
    print(n, len(fl), 'total MB %.1f' % (sum(s for _, s in fl) / 1048576))
