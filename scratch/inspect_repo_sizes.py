import os
import subprocess
from collections import defaultdict

root = r"d:\SKRIPSI INFORMATIKA"
out = subprocess.check_output(["git", "status", "-uall", "--porcelain"], text=True, encoding="utf-8", errors="replace").splitlines()
c = defaultdict(int)
sz = defaultdict(int)
for l in out:
    if l.startswith("??"):
        p = l[3:].strip('"')
        top = p.split("/")[0]
        c[top] += 1
        fp = os.path.join(root, p.replace("/", "\\"))
        if os.path.isfile(fp):
            sz[top] += os.path.getsize(fp)

print("=== UNTRACKED BY TOP-LEVEL ===")
for k in sorted(c, key=lambda x: -sz[x])[:35]:
    print(f"{c[k]:4d} files | {sz[k]/1048576:7.2f} MB | {k}")
print(f"TOTAL UNTRACKED: {sum(c.values())} files | {sum(sz.values())/1048576:.2f} MB")
