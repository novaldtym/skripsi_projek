import os, glob
from datetime import datetime

roots = [r"d:\SKRIPSI INFORMATIKA", r"d:\SKRIPSI INFORMATIKA\scratch", r"d:\SKRIPSI INFORMATIKA\02_AUDIT_EKSPERIMEN_REF27"]
items = []
for rt in roots:
    for p in glob.glob(os.path.join(rt, "*.py")) + glob.glob(os.path.join(rt, "*.pkl")) + glob.glob(os.path.join(rt, "*.json")):
        st = os.stat(p)
        ct = datetime.fromtimestamp(st.st_ctime)
        mt = datetime.fromtimestamp(st.st_mtime)
        if mt >= datetime(2026, 11, 12) or ct >= datetime(2026, 11, 12):
            items.append((ct, mt, os.path.relpath(p, r"d:\SKRIPSI INFORMATIKA"), st.st_size))

items.sort(key=lambda x: x[0])
print(f"{'CREATION TIME':19s} | {'MODIFIED TIME':19s} | {'SIZE':10s} | FILE")
print("-" * 105)
for ct, mt, name, sz in items:
    if any(k in name.lower() for k in ['v27', 'pro', 'skripsi', 'audit', 'ref27', 'reproduce', 'buku', 'daily', 'verify', 'registry', 'leak']):
        print(f"{ct.strftime('%Y-%m-%d %H:%M:%S')} | {mt.strftime('%Y-%m-%d %H:%M:%S')} | {sz:10d} | {name}")
