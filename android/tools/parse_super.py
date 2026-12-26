import struct,json,sys
IMG=r'AI-733_Android_full_no_userdata_20261226.img'
f=open(IMG,'rb'); SUPER=0x212000*512
def rd(off,n): f.seek(off); return f.read(n)
hoff=0x3000
hdr=rd(SUPER+hoff,256)
magic,maj,minor,hsize=struct.unpack_from('<IHHI',hdr,0)
tables_size=struct.unpack_from('<I',hdr,44)[0]
parts_t=struct.unpack_from('<III',hdr,80); ext_t=struct.unpack_from('<III',hdr,92); grp_t=struct.unpack_from('<III',hdr,104); bd_t=struct.unpack_from('<III',hdr,116)
print('meta header v%d.%d hsize=%d tables=%d'%(maj,minor,hsize,tables_size))
print('tables:',parts_t,ext_t,grp_t,bd_t)
tables=rd(SUPER+hoff+hsize,tables_size)
ext=[]
for i in range(ext_t[1]):
    ns,tt,td,ts=struct.unpack_from('<QIQI',tables,ext_t[0]+i*ext_t[2])
    ext.append((ns,tt,td,ts))
print('extents:',len(ext))
for i,e in enumerate(ext): print(' ext',i,e)
parts=[]
for i in range(parts_t[1]):
    e=tables[parts_t[0]+i*parts_t[2]:parts_t[0]+(i+1)*parts_t[2]]
    name=e[:36].split(b'\0')[0].decode(); attr,fe,ne,gi=struct.unpack_from('<IIII',e,36)
    es=ext[fe:fe+ne]; sec=sum(x[0] for x in es)
    print(' part %-16s attr=%#x ext[%d:%d] sectors=%d bytes=%d group=%d ext=%s'%(name,attr,fe,ne,sec,sec*512,gi,es))
    parts.append(dict(name=name,attr=attr,first_extent=fe,num_extents=ne,group=gi,sectors=sec,bytes=sec*512,extents=es))
for i in range(grp_t[1]):
    b=tables[grp_t[0]+i*grp_t[2]:grp_t[0]+(i+1)*grp_t[2]]
    name=b[:36].split(b'\0')[0].decode(); flags,mx=struct.unpack_from('<IQ',b,36)
    print(' group',i,name,'flags',flags,'max_size',mx)
for i in range(bd_t[1]):
    b=tables[bd_t[0]+i*bd_t[2]:bd_t[0]+(i+1)*bd_t[2]]
    fls,al,alo,sz=struct.unpack_from('<QIIQ',b,0); pn=b[24:60].split(b'\0')[0].decode()
    print(' bdev',i,'first_logical_sector',fls,'align',al,'align_off',alo,'size',sz,hex(sz),'name',pn)
json.dump(parts,open('raw/super_lp_parts.json','w'),indent=1)
