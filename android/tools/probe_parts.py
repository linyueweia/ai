# -*- coding: utf-8 -*-
import struct, json, re, hashlib
IMG = r'AI-733_Android_full_no_userdata_20261226.img'
SECT = 512
def rd(off, n):
    with open(IMG, 'rb') as f:
        f.seek(off); return f.read(n)
# GPT from raw/gpt.json (produces names LBA start/end)
gpt = json.load(open('raw/gpt.json'))
print(type(gpt), list(gpt)[:5] if isinstance(gpt, dict) else gpt[:2])
parts = gpt['parts'] if isinstance(gpt, dict) and 'parts' in gpt else gpt
out = {}
for pp in parts:
    name = pp.get('name'); lba = pp.get('first') or pp.get('start') or pp.get('first_lba'); end = pp.get('last') or pp.get('end') or pp.get('last_lba')
    if name is None: continue
    if name in ('userdata',): continue
    off = lba * SECT; ln = (end - lba + 1) * SECT
    if name in ('super', 'boot', 'recovery'):
        pass
    if name == 'userdata':
        continue
    # sample up to 8MB for stats; small parts fully
    if name == 'super':
        out[name] = {'lba': lba, 'end': end, 'bytes': ln}; continue
    data = rd(off, min(ln, 16 << 20))
    nz = [i for i, b in enumerate(data) if b]
    rec = {'lba': lba, 'end': end, 'bytes': ln, 'size_read': len(data),
           'magic': data[:16].hex() if nz else '',
           'first_nz': nz[0] if nz else None, 'last_nz': nz[-1] if nz else None,
           'nz_bytes': len(nz)}
    if ln <= (16 << 20):
        full = rd(off, ln)
        nzf = max((i for i, b in enumerate(full) if b), default=None)
        rec['last_nz'] = nzf; rec['nz_bytes'] = sum(1 for b in full if b)
        ss = [m.group().decode('latin1') for m in re.finditer(rb'[ -~]{6,}', full)]
        rec['strings_n'] = len(ss)
        rec['strings_sample'] = ss[:60]
        rec['sha256_nonzero_span'] = hashlib.sha256(full[:nzf+1]).hexdigest() if nzf is not None else None
    out[name] = rec
    print('\n==', name, rec['lba'], rec['end'], ln, 'first_nz', rec['first_nz'], 'last_nz', rec['last_nz'], 'magic', rec['magic'])
    if 'strings_sample' in rec: print('  strings:', rec['strings_sample'][:25])
json.dump(out, open('raw/partitions.json', 'w'), indent=1, ensure_ascii=False)
