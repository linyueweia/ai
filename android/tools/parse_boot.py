# -*- coding: utf-8 -*-
import struct, json, hashlib, gzip, io, os, sys
IMG = r'AI-733_Android_full_no_userdata_20261226.img'
f = open(IMG, 'rb')
def rd(o, n):
    f.seek(o); return f.read(n)
gpt = {p['name']: p for p in json.load(open('raw/gpt.json'))}
def base(name): return gpt[name]['first'] * 512
out = {}
os.makedirs('out/boot', exist_ok=True)
for name in ('boot', 'recovery'):
    b = base(name); hdr = rd(b, 2048)
    magic, ks, kaddr, rs, raddr, ss, saddr, tags, page, hv, osv = struct.unpack_from('<8sIIIIIIIIII', hdr, 0)
    h = {'magic': magic.decode(), 'kernel_size': ks, 'kernel_addr': hex(kaddr), 'ramdisk_size': rs, 'ramdisk_addr': hex(raddr),
         'second_size': ss, 'second_addr': hex(saddr), 'tags_addr': hex(tags), 'page_size': page, 'header_version': hv,
         'os_version': hex(osv), 'os_patch': '%d-%02d' % ((osv >> 25) & 0x7f, (osv >> 21) & 0xf) if (osv >> 25) & 0x7f else '',
         'name': hdr[48:64].split(b'\0')[0].decode('latin1'), 'cmdline': hdr[64:576].split(b'\0')[0].decode('latin1'),
         'id': hdr[576:608].hex(), 'extra_cmdline': hdr[608:1632].split(b'\0')[0].decode('latin1')}
    o = 1632
    rdtbo_size = struct.unpack_from('<I', hdr, o)[0]; rdtbo_off = struct.unpack_from('<Q', hdr, o+4)[0]
    hsz = struct.unpack_from('<I', hdr, o+12)[0]; dtb_size = struct.unpack_from('<I', hdr, o+16)[0]; dtb_addr = struct.unpack_from('<Q', hdr, o+20)[0]
    h.update({'recovery_dtbo_size': rdtbo_size, 'recovery_dtbo_offset': rdtbo_off, 'header_size': hsz, 'dtb_size': dtb_size, 'dtb_addr': hex(dtb_addr)})
    def up(x): return (x + page - 1) // page * page
    k_off = up(page); r_off = k_off + up(ks); s_off = r_off + up(rs) if rs else r_off
    h.update({'kernel_file_off': k_off, 'ramdisk_file_off': r_off, 'second_file_off': s_off, 'second_format': rd(b + s_off, 4).decode('latin1')})
    # hashes + kernel version
    kb = rd(b + k_off, ks)
    h['kernel_sha256'] = hashlib.sha256(kb).hexdigest()
    i = kb.find(b'Linux version ')
    h['kernel_version'] = kb[i:kb.find(b'\n', i)].decode('latin1', 'replace') if i >= 0 else ''
    # kernel embedded dtb? find dtb after kernel? skip
    rb = rd(b + r_off, rs)
    h['ramdisk_sha256'] = hashlib.sha256(rb).hexdigest(); h['ramdisk_head'] = rb[:16].hex()
    # decompress ramdisk gzip+cpio
    files = []
    try:
        g = gzip.decompress(rb)
        # cpio newc parse
        p = 0
        while p + 110 <= len(g):
            if g[p:p+6] not in (b'070701', b'070702'): break
            ns = int(g[p+94:p+102], 16); fs = int(g[p+54:p+62], 16)
            nm = g[p+110:p+110+ns-1].decode('utf-8', 'replace')
            dat = p + ((110 + ns + 3) & ~3)
            if nm == 'TRAILER!!!': break
            files.append((nm, fs)); p = dat + ((fs + 3) & ~3)
    except Exception as e:
        h['ramdisk_err'] = str(e)
    h['ramdisk_files'] = len(files)
    h['ramdisk_list'] = files
    # RSCE (second)
    sb = rd(b + s_off, ss)
    if sb[:4] == b'RSCE':
        r = {'magic': 'RSCE', 'version': sb[8:12].hex(), 'entries': []}
        n = struct.unpack_from('<I', sb, 12)[0]
        for i in range(n):
            e = sb[0x200 + i * 0x200: 0x200 + (i + 1) * 0x200]
            nm = e[:0x100].split(b'\0')[0].decode('latin1')
            typ, off, sz, pad = struct.unpack_from('<IIII', e, 0x100)
            fo = off * 512
            data = sb[fo:fo + sz]
            ent = {'idx': i, 'name': nm, 'type': typ, 'offset': fo, 'size': sz, 'sha256': hashlib.sha256(data).hexdigest()}
            if data[:4] == b'\xd0\x0d\xfe\xed':
                ent['fdt_totalsize'] = struct.unpack_from('>I', data, 4)[0]
                sys.path.insert(0, 'tools'); import fdt2dts
                root, rsv, info = fdt2dts.parse(data)
                pr = dict(root.props)
                ent['model'] = pr.get('model', b'').split(b'\0')[0].decode()
                ent['compatible'] = pr.get('compatible', b'').replace(b'\0', b' ').decode().strip()
                os.makedirs('out/boot/' + name, exist_ok=True)
                open('out/boot/%s/%s' % (name, nm), 'wb').write(data)
            elif data[:2] == b'BM':
                open('out/boot/%s/%s' % (name, nm), 'wb').write(data)
                ent['bmp'] = {'w': struct.unpack_from('<i', data, 18)[0], 'h': struct.unpack_from('<i', data, 22)[0], 'bpp': struct.unpack_from('<H', data, 28)[0]}
            r['entries'].append(ent)
        h['rsce'] = r
    out[name] = h
    print('\n==', name, json.dumps({k: v for k, v in h.items() if k not in ('ramdisk_list',)}, ensure_ascii=False, indent=0)[:1800])
    print('  ramdisk files', len(files), files[:12])
json.dump(out, open('raw/boot.json', 'w'), indent=1, ensure_ascii=False)
for n in ('boot','recovery'):
    h=out[n]; print(n,'ramdisk files',h['ramdisk_files'])
