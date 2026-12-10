# -*- coding: utf-8 -*-
"""对比多份 dtb 的节点结构 / status / compatible / reg，输出 markdown 报告。

用法: python compare_dtb.py <标题:A.dtb> <标题:B.dtb> [...] > out.md
"""
import struct
import sys

sys.path.insert(0, r"D:\Hermes\tools")
import fdt2dts


def flat(path):
    blob = open(path, "rb").read()
    root, rsv, info = fdt2dts.parse(blob)
    out = {}

    def walk(node, prefix):
        p = (prefix.rstrip("/") + "/" + node.name) if node.name else "/"
        out[p] = dict((k, v) for k, v in node.props)
        for ch in node.children:
            walk(ch, p)
    walk(root, "")
    return root, out


def sval(v):
    if v is None:
        return "—"
    if v.endswith(b"\x00") and all(0x20 <= c < 0x7f for c in v[:-1]):
        return v.split(b"\x00")[0].decode("utf-8", "replace")
    return " ".join("%02x" % c for c in v[:12]) + ("…" if len(v) > 12 else "")


def main():
    pairs = [a.split(":", 1) for a in sys.argv[1:]]
    loaded = [(t, p) + flat(p) for t, p in pairs]
    base_t, base_p, _r, base = loaded[0]
    print("# 设备树对比\n")
    print("基准：**%s**（`%s`）\n" % (base_t, base_p))
    print("| 项 | %s | %s |" % (base_t, " | ".join(t for t, _, _, _ in loaded[1:])))
    print("|---|" + "---|" * (len(loaded[1:]) + 1))
    rows = []
    for t, p, root, d in loaded[1:]:
        rows.append((t, len(d), len(set(d) - set(base)), len(set(base) - set(d)),
                     sval(dict(root.props).get("model")) if False else
                     sval(d.get("/", {}).get("model"))))
    print("| 节点总数 | %d | %s |" % (len(base), " | ".join(str(r[1]) for r in rows)))
    print("| 独有节点 | — | %s |" % " | ".join(str(r[2]) for r in rows))
    print("| 缺失节点 | — | %s |" % " | ".join(str(r[3]) for r in rows))
    print("| model | %s | %s |" % (sval(base["/"].get("model")),
                                   " | ".join(r[4] for r in rows)))
    print()

    for t, p, root, d in loaded[1:]:
        print("## %s vs %s\n" % (base_t, t))
        only_b = sorted(set(d) - set(base))
        only_a = sorted(set(base) - set(d))
        if only_b:
            print("### 只在 %s 里有的节点（%d）\n" % (t, len(only_b)))
            for x in only_b[:80]:
                print("- `%s`  %s" % (x, sval(d[x].get("compatible"))))
            if len(only_b) > 80:
                print("- … 其余 %d 个省略" % (len(only_b) - 80))
            print()
        if only_a:
            print("### 只在 %s 里有的节点（%d）\n" % (base_t, len(only_a)))
            for x in only_a[:80]:
                print("- `%s`  %s" % (x, sval(base[x].get("compatible"))))
            if len(only_a) > 80:
                print("- … 其余 %d 个省略" % (len(only_a) - 80))
            print()
        st = [(x, sval(base[x].get("status")), sval(d[x].get("status")))
              for x in sorted(set(base) & set(d))
              if sval(base[x].get("status")) != sval(d[x].get("status"))]
        if st:
            print("### status 不同（%d）\n" % len(st))
            print("| 节点 | %s | %s |" % (base_t, t))
            print("|---|---|---|")
            for x, a, b in st:
                print("| `%s` | %s | %s |" % (x, a, b))
            print()
        cp = [(x, sval(base[x].get("compatible")), sval(d[x].get("compatible")))
              for x in sorted(set(base) & set(d))
              if sval(base[x].get("compatible")) != sval(d[x].get("compatible"))]
        if cp:
            print("### compatible 不同（%d）\n" % len(cp))
            print("| 节点 | %s | %s |" % (base_t, t))
            print("|---|---|---|")
            for x, a, b in cp[:60]:
                print("| `%s` | %s | %s |" % (x, a, b))
            print()
        rg = [(x, sval(base[x].get("reg")), sval(d[x].get("reg")))
              for x in sorted(set(base) & set(d))
              if sval(base[x].get("reg")) != sval(d[x].get("reg"))]
        if rg:
            print("### reg 不同（%d，仅列前 25）\n" % len(rg))
            print("| 节点 | %s | %s |" % (base_t, t))
            print("|---|---|---|")
            for x, a, b in rg[:25]:
                print("| `%s` | %s | %s |" % (x, a, b))
            print()


if __name__ == "__main__":
    main()
