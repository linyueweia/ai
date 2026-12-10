# -*- coding: utf-8 -*-
"""极简 ext4 只读浏览/提取器（纯 Python，用于整盘镜像内的分区）。

用法：
  python ai733_ext4.py <img> <part_offset_bytes> ls [子路径]
  python ai733_ext4.py <img> <part_offset_bytes> get <绝对路径> <输出文件>
  python ai733_ext4.py <img> <part_offset_bytes> find <通配符> [--max=N]

支持：extents（含深度树）、inline dir 不处理、htree 目录按线性读（条目仍在块内）、
      fast/slow symlink、稀疏文件。
"""
import fnmatch
import struct
import sys

S_IFMT = 0o170000
S_IFDIR = 0o040000
S_IFREG = 0o100000
S_IFLNK = 0o120000


class Ext4(object):
    def __init__(self, img, base):
        self.f = open(img, "rb")
        self.base = base
        sb = self.pread(base + 1024, 1024)
        if struct.unpack_from("<H", sb, 0x38)[0] != 0xEF53:
            raise SystemExit("不是 ext2/3/4（分区偏移 %#x）" % base)
        self.bs = 1024 << struct.unpack_from("<I", sb, 0x18)[0]
        self.ipg = struct.unpack_from("<I", sb, 0x28)[0]
        self.inode_size = struct.unpack_from("<H", sb, 0x58)[0] or 128
        self.first_data = struct.unpack_from("<I", sb, 0x14)[0]
        self.blocks_count = struct.unpack_from("<I", sb, 0x4)[0]
        self.is64 = struct.unpack_from("<I", sb, 0x60)[0] & 0x80
        self.desc_size = struct.unpack_from("<H", sb, 0xFE)[0] if self.is64 else 32
        if self.desc_size < 32:
            self.desc_size = 32
        self.label = sb[0x78:0x88].split(b"\x00")[0].decode("utf-8", "replace")
        self._ino_cache = {}

    def pread(self, off, n):
        self.f.seek(off)
        return self.f.read(n)

    # ---------- inode ----------
    def inode(self, ino):
        if ino in self._ino_cache:
            return self._ino_cache[ino]
        g = (ino - 1) // self.ipg
        idx = (ino - 1) % self.ipg
        gd = self.pread(self.base + (self.first_data + 1) * self.bs + g * self.desc_size,
                        self.desc_size)
        itab = struct.unpack_from("<I", gd, 8)[0]
        if self.desc_size >= 64:
            itab |= struct.unpack_from("<I", gd, 40)[0] << 32
        raw = self.pread(self.base + itab * self.bs + idx * self.inode_size, self.inode_size)
        self._ino_cache[ino] = raw
        return raw

    def i_mode(self, raw):
        return struct.unpack_from("<H", raw, 0)[0]

    def i_size(self, raw):
        lo = struct.unpack_from("<I", raw, 4)[0]
        hi = struct.unpack_from("<I", raw, 0x6C)[0] if self.inode_size >= 0x70 else 0
        if self.i_mode(raw) & S_IFMT == S_IFREG:
            return lo | (hi << 32)
        return lo

    def i_blocks(self, raw):
        return self.i_size(raw)

    def extents(self, node):
        out = []
        # ext4_extent_header: magic(2) entries(2) max(2) depth(2) generation(4)
        magic, n, _mx, depth = struct.unpack_from("<HHHH", node, 0)
        if magic != 0xF30A:
            raise ValueError("bad extent magic %#x" % magic)
        for i in range(n):
            e = node[12 + 12 * i: 24 + 12 * i]
            if depth == 0:
                lblk, ln, hi, lo = struct.unpack("<IHHI", e)
                if ln > 32768:
                    ln -= 32768
                out.append((lblk, lo | (hi << 32), ln))
            else:
                _lblk, lo, hi, _ = struct.unpack("<IIHH", e)
                child = self.pread(self.base + (lo | (hi << 32)) * self.bs, self.bs)
                out += self.extents(child)
        return out

    def read_file(self, ino):
        raw = self.inode(ino)
        mode = self.i_mode(raw)
        size = self.i_size(raw)
        if mode & S_IFMT == S_IFLNK and size < 60:
            return raw[40:40 + size]
        data = bytearray()
        if size == 0:
            return b""
        if struct.unpack_from("<H", raw, 40)[0] == 0xF30A:
            for lblk, pblk, ln in sorted(self.extents(raw[40:100])):
                data += self.pread(self.base + pblk * self.bs, ln * self.bs)
        else:  # 间接块（老格式）
            ptrs = struct.unpack_from("<15I", raw, 40)
            for p in ptrs[:12]:
                if p:
                    data += self.pread(self.base + p * self.bs, self.bs)

        def walk(p, level):
            if not p:
                return b""
            blk = self.pread(self.base + p * self.bs, self.bs)
            ptrs = struct.unpack_from("<%dI" % (self.bs // 4), blk, 0)
            if level == 0:
                return b"".join(self.pread(self.base + q * self.bs, self.bs)
                                for q in ptrs if q)
            return b"".join(walk(q, level - 1) for q in ptrs if q)

        if not (struct.unpack_from("<H", raw, 40)[0] == 0xF30A):
            ptrs = struct.unpack_from("<15I", raw, 40)
            data += walk(ptrs[12], 0) + walk(ptrs[13], 1) + walk(ptrs[14], 2)
        return bytes(data[:size])

    # ---------- directory ----------
    def listdir(self, ino):
        data = self.read_file(ino)
        out = []
        i = 0
        while i + 8 <= len(data):
            e_ino, rec_len = struct.unpack_from("<IH", data, i)
            name_len = data[i + 6]
            ftype = data[i + 7]
            if rec_len < 8 or i + rec_len > len(data):
                break
            if e_ino and name_len:
                nm = data[i + 8:i + 8 + name_len].decode("utf-8", "replace")
                if nm not in (".", ".."):
                    out.append((nm, e_ino, ftype))
            i += rec_len
        return out

    def resolve(self, path):
        ino = 2
        for part in [p for p in path.split("/") if p and p != "."]:
            found = None
            for nm, i2, ft in self.listdir(ino):
                if nm == part:
                    found = i2
                    break
            if found is None:
                return None
            ino = found
        return ino

    def walk(self, ino=2, prefix="/"):
        for nm, i2, ft in self.listdir(ino):
            p = prefix.rstrip("/") + "/" + nm
            raw = self.inode(i2)
            mode = self.i_mode(raw)
            if mode & S_IFMT == S_IFDIR:
                yield p + "/", i2, "dir", 0
                for x in self.walk(i2, p):
                    yield x
            elif mode & S_IFMT == S_IFLNK:
                yield p, i2, "link", self.i_size(raw)
            elif mode & S_IFMT == S_IFREG:
                yield p, i2, "file", self.i_size(raw)
            else:
                yield p, i2, "other", 0


def main():
    img, base = sys.argv[1], int(sys.argv[2], 0)
    cmd = sys.argv[3] if len(sys.argv) > 3 else "ls"
    ex = Ext4(img, base)
    print("# %s  block=%d ipg=%d inode=%d label=%r"
          % (img, ex.bs, ex.ipg, ex.inode_size, ex.label))
    if cmd == "ls":
        path = sys.argv[4] if len(sys.argv) > 4 else "/"
        ino = ex.resolve(path)
        if ino is None:
            raise SystemExit("路径不存在: %s" % path)
        for nm, i2, ft in sorted(ex.listdir(ino)):
            raw = ex.inode(i2)
            mode = ex.i_mode(raw)
            kind = {S_IFDIR: "d", S_IFREG: "-", S_IFLNK: "l"}.get(mode & S_IFMT, "?")
            print("%s %10d  ino=%-7d %s" % (kind, ex.i_size(raw), i2, nm))
    elif cmd == "get":
        src, dst = sys.argv[4], sys.argv[5]
        ino = ex.resolve(src)
        if ino is None:
            raise SystemExit("路径不存在: %s" % src)
        data = ex.read_file(ino)
        open(dst, "wb").write(data)
        print("get %s -> %s  %d bytes" % (src, dst, len(data)))
    elif cmd == "find":
        pat = sys.argv[4]
        mx = 200
        for a in sys.argv[5:]:
            if a.startswith("--max="):
                mx = int(a.split("=")[1])
        n = 0
        for p, i2, k, sz in ex.walk():
            if k != "file":
                continue
            if fnmatch.fnmatch(p.lower(), pat.lower()):
                print("%10d  %s" % (sz, p))
                n += 1
                if n >= mx:
                    print("... 截断于 %d 条" % mx)
                    break
        print("# 共 %d 条" % n)
    elif cmd == "tree":
        depth = int(sys.argv[4]) if len(sys.argv) > 4 else 2
        for p, i2, k, sz in ex.walk():
            if p.count("/") - 1 <= depth:
                print("%-4s %10d  %s" % (k, sz, p))


if __name__ == "__main__":
    main()
