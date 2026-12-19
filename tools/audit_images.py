#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""audit_images.py - 分析 docs/ 中图片的引用情况与内容重复。"""
import glob
import hashlib
import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)

BACKSLASH = chr(92)
SLASH = "/"


def norm(p):
    return p.replace(BACKSLASH, SLASH)


# ---- 1. 收集引用 ----
ref_files = []
patterns = ["docs/**/*.md", "docs/**/*.css", "docs/**/*.html", "docs/**/*.js",
            "docs/**/*.py", "docs/*.md", "mkdocs.yml", "README.md"]
scanned = set()
for pat in patterns:
    for f in glob.glob(pat, recursive=True):
        f = norm(f)
        if f in scanned:
            continue
        scanned.add(f)
        if f.startswith(norm("docs/assets/images")):
            continue
        try:
            s = open(f, encoding="utf-8", errors="replace").read()
        except Exception:
            continue
        for m in re.finditer(r"[\w\-./]*images/[\w\-./]+\.(?:png|jpe?g|gif|svg|webp)",
                             s, re.I):
            ref_files.append((f, norm(m.group(0))))


def resolve(u, srcfile):
    u = u.split("#")[0].split("?")[0]
    u = u.lstrip("./")
    cands = [u,
             os.path.join("docs", u),
             os.path.join(os.path.dirname(srcfile), u)]
    for c in cands:
        c = norm(c)
        if os.path.isfile(c):
            return c
    return None


resolved = set()
unresolved = []
for f, u in ref_files:
    r = resolve(u, f)
    if r:
        resolved.add(norm(r))
    else:
        unresolved.append((f, u))

# ---- 2. 磁盘图片 ----
disk = []
for f in glob.glob("docs/**/*", recursive=True):
    f = norm(f)
    if os.path.isfile(f) and re.search(r"\.(png|jpe?g|gif|svg|webp)$", f, re.I):
        disk.append(f)
disk_set = set(disk)
unref = sorted(disk_set - resolved)

print(f"引用条目 {len(ref_files)} -> 解析命中 {len(resolved)} 个文件")
print(f"磁盘图片 {len(disk_set)} 个")
print(f"未被引用的图片 {len(unref)} 个")
for u in unref:
    print("   ", u)
if unresolved:
    print("引用悬空（引用了但文件不存在）:", len(unresolved))
    seen = set()
    for f, u in unresolved:
        if u in seen:
            continue
        seen.add(u)
        print(f"    {f}: {u}")

# ---- 3. 内容重复 ----
byhash = defaultdict(list)
for f in disk:
    h = hashlib.md5(open(f, "rb").read()).hexdigest()
    byhash[h].append(f)
dups = {h: fs for h, fs in byhash.items() if len(fs) > 1}
n_dup_files = sum(len(fs) - 1 for fs in dups.values())
print(f"\n内容完全相同的图片: {len(dups)} 组（冗余 {n_dup_files} 个文件）")
for h, fs in sorted(dups.items(), key=lambda x: -len(x[1])):
    print(f"   x{len(fs)}: {sorted(fs)}")

# ---- 4. 汇总可安全删除清单 ----
safe_delete = sorted(set(unref))
print(f"\n建议删除（未引用）: {len(safe_delete)} 个")
json.dump({"unref": safe_delete,
           "dup_groups": {h: fs for h, fs in dups.items()},
           "resolved": sorted(resolved),
           "disk": sorted(disk_set)},
          open(os.path.join(ROOT, "image_audit.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("清单已写入 image_audit.json")
