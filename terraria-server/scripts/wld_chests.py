#!/usr/bin/env python3
"""Terraria 1.4.5 (format 326) 世界文件箱子扫描器
依据 decomp/src/Terraria.IO/WorldFile.cs 的 LoadFileFormatHeader/LoadHeader/LoadChests 逻辑实现。
用法: python3 wld_chests.py <world.wld> [搜索关键词]
"""
import struct, sys, json, re

def read_7bit_string(d, q):
    n = 0; shift = 0
    while True:
        b = d[q]; q += 1
        n |= (b & 0x7F) << shift
        if not (b & 0x80):
            break
        shift += 7
    return d[q:q + n].decode("utf-8", "replace"), q + n

def main():
    path = sys.argv[1]
    keyword = sys.argv[2] if len(sys.argv) > 2 else None
    data = open(path, "rb").read()

    # --- LoadFileFormatHeader ---
    ver = struct.unpack_from("<i", data, 0)[0]
    assert data[4:11] == b"relogic", "magic 不符"
    ftype = data[11]
    rev = struct.unpack_from("<i", data, 12)[0]
    q = 24  # version(4)+magic(7)+type(1)+revision(4)+favorites(8)
    (num,) = struct.unpack_from("<h", data, q); q += 2
    positions = list(struct.unpack_from(f"<{num}i", data, q)); q += 4 * num
    (icount,) = struct.unpack_from("<H", data, q); q += 2
    q += (icount + 7) // 8  # importance 位图（本工具不需要）
    print(f"版本={ver} 修订={rev} fileType={ftype}")
    print(f"section 指针: {positions}")
    print(f"箱子区: {positions[1]} → {positions[2]}  ({positions[2]-positions[1]} 字节)")

    # --- LoadChests（version >= 294）：箱子区 = positions[2] → positions[3] ---
    q = positions[2]
    end = positions[3]
    (chest_count,) = struct.unpack_from("<h", data, q); q += 2
    print(f"箱子数量: {chest_count}\n")

    # 物品 ID → 名称映射
    idmap = {}
    here = os.path.dirname(os.path.abspath(__file__))
    for mp in ("items_map.json",
               os.path.join(here, "items_map.json"),
               os.path.join(here, "examples", "items_map.json"),
               "/opt/terraria/scripts/items_map.json"):
        try:
            raw = json.load(open(mp, encoding="utf-8"))
            if isinstance(raw, dict):
                for k, v in raw.items():
                    if isinstance(v, str) and k.isdigit():
                        idmap[int(k)] = v
            if idmap:
                break
        except Exception:
            pass
    idmap[0] = "(空)"

    chests = []
    for ci in range(chest_count):
        x, y = struct.unpack_from("<ii", data, q); q += 8
        name, q = read_7bit_string(data, q)
        (icnt,) = struct.unpack_from("<i", data, q); q += 4
        items = []
        for _ in range(icnt):
            (stack,) = struct.unpack_from("<h", data, q); q += 2
            if stack != 0:
                (item_id,) = struct.unpack_from("<i", data, q); q += 4
                prefix = data[q]; q += 1
                cnt = 1 if stack < 0 else stack
                items.append((item_id, prefix, cnt))
            else:
                items.append((0, 0, 0))
        chests.append({"x": x, "y": y, "name": name, "items": items})

    # --- 输出 ---
    kw = re.compile(keyword) if keyword else None
    hits = []
    for c in chests:
        lines = []
        for iid, pre, cnt in c["items"]:
            if iid == 0:
                continue
            nm = idmap.get(iid, f"ID:{iid}")
            lines.append(f"    {nm} x{cnt}" + (f" [前缀{pre}]" if pre else ""))
        body = "\n".join(lines)
        if kw and not (kw.search(body) or kw.search(c["name"])):
            continue
        print(f"箱子 \"{c['name']}\" @ tile({c['x']},{c['y']}) — {len([l for l in lines if l.strip()])} 种物品")
        print(body if body else "    (空)")
        print()
        hits.append(c)

    print(f"共 {chest_count} 个箱子" + (f"，匹配 {len(hits)} 个" if kw else ""))

import os
if __name__ == "__main__":
    main()
