# -*- coding: utf-8 -*-
import os,struct,sys,hashlib
sys.path.insert(0,'tools'); import fdt2dts
IMG=r'AI-733_Android_full_no_userdata_20261226.img'
f=open(IMG,'rb')
def rd(off,n): f.seek(off); return f.read(n)
def sha(b): return hashlib.sha256(b).hexdigest()
def save(path,data):
    os.makedirs(os.path.dirname(path),exist_ok=True); open(path,'wb').write(data); return len(data)
def dts(dtb,path,comment=''):
    root,rsv,_=fdt2dts.parse(dtb)
    txt=fdt2dts.to_dts(root,rsv,header_comment=comment)
    os.makedirs(os.path.dirname(path),exist_ok=True)
    open(path,'w',encoding='utf-8',newline='\n').write(txt)
    return root

# --- idbloader ---
slot=rd(0x8000,0x80000)
doff=slot.find(b'\xd0\x0d\xfe\xed')
dtb_len=struct.unpack_from('>I',slot,doff+4)[0]
idb_len=doff+dtb_len
print('idb doff',hex(doff),'dtb_len',dtb_len,'idb_len',idb_len,hex(idb_len),'rstrip0',len(slot.rstrip(b'\0')))
# check if content after idb_len nonzero?
tail=slot[idb_len:]
print('tail after dtb:',tail[:16].hex(), 'nonzero bytes in slot after idb_len:', len(tail)-tail.count(0), 'last nz', max([i for i,x in enumerate(slot) if x], default=-1))
idb=slot[:idb_len]; save('out/u-boot/idbloader.img',idb)
spl=slot[doff:idb_len]; save('out/u-boot/idbloader-spl.dtb',spl)
root=dts(spl,'out/u-boot/idbloader-spl.dts','原厂 Android 导出镜像：idbloader(0x8000) 内嵌 SPL 设备树（model=RK3588 Evaluation Board）')
print('SPL model',dict(root.props).get('model'))
# copies
for o in [0x88000,0x108000,0x188000,0x208000]:
    print('copy',hex(o),'identical:',rd(o,idb_len)==idb)

# --- uboot FIT ---
ubpart=rd(0x4000*512,4*1024*1024)
save('out/u-boot/uboot-partition-4MiB.img',ubpart)
total=struct.unpack_from('>I',ubpart,4)[0]
fit=ubpart[:total]
save('out/u-boot/u-boot.itb',fit)
root,rsv,_=fdt2dts.parse(fit)
open('out/u-boot/fit-structure.dts','w',encoding='utf-8',newline='\n').write(fdt2dts.to_dts(root,rsv,'原厂 Android uboot 分区 FIT 结构'))
imgs=[]
for ch in root.children:
    if ch.name=='images':
        for im in ch.children:
            p=dict(im.props); size=struct.unpack('>I',p['data-size'])[0]; pos=struct.unpack('>I',p['data-position'])[0]
            desc=p.get('description',b'').split(b'\0')[0].decode('latin1')
            ext='.dtb' if p.get('type',b'').rstrip(b'\0')==b'flat_dt' else '.bin'
            data=fit[pos:pos+size]
            imgs.append((im.name,desc,pos,size,ext,data))
            save('out/u-boot/fit/%s%s'%(im.name,ext),data)
            print('FIT',im.name,desc,'pos',hex(pos),'size',size,'sha',sha(data)[:16])
for nm,desc,pos,size,ext,data in imgs:
    if ext=='.dtb':
        root2=dts(data,'out/u-boot/fit/%s.dts'%nm,'原厂 U-Boot 控制设备树（FIT images/%s）'%nm)
        print('uboot fdt model',dict(root2.props).get('model'),dict(root2.props).get('compatible'))

# --- dtbo ---
dtbo=rd(0xa000*512,4*1024*1024)
magic,total,hs,es,cnt,off=struct.unpack_from('>IIIIII',dtbo,0)
print('dtbo',hex(magic),total,hs,es,cnt,off)
for i in range(cnt):
    sz,do=struct.unpack_from('>II',dtbo,off+i*es)
    b=dtbo[do:do+sz]
    save('out/dtbo/overlay-%d.dtb'%i,b)
    root3=dts(b,'out/dtbo/overlay-%d.dts'%i,'原厂 Android dtbo 分区 overlay #%d'%i)
    print('overlay',i,'size',sz,'model',dict(root3.props).get('model'), 'root props',list(dict(root3.props).keys()), 'children',[c.name for c in root3.children][:10])
f.close()
