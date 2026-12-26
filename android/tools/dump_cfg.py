import sys,json,os
sys.path.insert(0,'tools'); import ext4_reader as E
IMG=r'AI-733_Android_full_no_userdata_20261226.img'
parts={p['name']:p for p in json.load(open('raw/super_lp_parts.json'))}
exs={}
def getex(pn):
    if pn not in exs:
        exs[pn]=E.Ext4(IMG,0x42400000+parts[pn]['extents'][0][2]*512)
    return exs[pn]
def fetch(pn,path,out):
    ex=getex(pn); ino=ex.resolve(path)
    if ino is None: print('MISS',pn,path); return None
    data=ex.read_file(ino)
    os.makedirs(os.path.dirname(out),exist_ok=True)
    open(out,'wb').write(data); return data
wanted_vendor=[
 '/build.prop','/etc/audio_policy_configuration.xml','/etc/audio_policy_volumes_drc.xml','/etc/audio_effects.xml',
 '/etc/default_volume_tables.xml','/etc/usb_audio_policy_configuration.xml','/etc/a2dp_audio_policy_configuration_7_0.xml',
 '/etc/HwComposerEnv.xml','/etc/display_settings.xml','/etc/media_codecs.xml','/etc/media_codecs_c2.xml','/etc/media_codecs_performance.xml','/etc/media_profiles_V1_0.xml',
 '/etc/external_camera_config.xml','/etc/camera/camera3_profiles.xml','/etc/camera/camera3_profiles_default.xml',
 '/etc/ueventd.rc','/etc/fstab','/etc/fstab.rk30board','/etc/init.insmod.cfg','/etc/init.insmod.sh',
 '/etc/bluetooth/bt_vendor.conf','/etc/bluetooth/rtkbt.conf','/etc/wifi/wpa_config.txt','/etc/wifi/wpa_supplicant.conf','/etc/wifi/wpa_supplicant_overlay.conf','/etc/wifi/p2p_supplicant_overlay.conf',
 '/bin/init.insmod.sh','/bin/flash_img.sh',
 '/etc/init/hw/init.rk30board.rc','/etc/init/hw/init.rk3588.rc','/etc/init/hw/init.rockchip.rc','/etc/init/hw/init.connectivity.rc','/etc/init/hw/init.rk30board.usb.rc','/etc/init/hw/init.rk30board.environment.rc','/etc/init/hw/init.mount_all.rc',
 '/etc/init/android.hardware.wifi@1.0-service.rc','/etc/init/android.hardware.bluetooth@1.0-service.rc','/etc/init/android.hardware.sensors@1.0-service.rc','/etc/init/android.hardware.audio.service.rc','/etc/init/hostapd.android.rc','/etc/init/init.tee-supplicant.rc','/etc/init/power-aidl-rockchip.rc','/etc/init/lights-rockchip.rc','/etc/init/vndservicemanager.rc',
 '/etc/vintf/manifest.xml','/etc/vintf/compatibility_matrix.xml',
]
for w in wanted_vendor:
    fetch('vendor',w,'out/android/vendor'+w)
for pn in ['odm','vendor_dlkm','odm_dlkm']:
    for path in ['/etc/build.prop']:
        fetch(pn,path,'out/android/%s%s'%(pn,path))
# modules metadata
for f in ['/lib/modules/modules.load','/lib/modules/modules.dep','/lib/modules/modules.alias','/lib/modules/modules.softdep']:
    fetch('vendor_dlkm',f,'out/android/vendor_dlkm'+f)
print('done')
