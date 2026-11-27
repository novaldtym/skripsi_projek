import os, re

base = r"d:\SKRIPSI INFORMATIKA"
matches = []

for root, dirs, files in os.walk(base):
    for f in files:
        if f.endswith((".py", ".json", ".md")):
            p = os.path.join(root, f)
            try:
                with open(p, "r", encoding="utf-8", errors="ignore") as fl:
                    content = fl.read()
                    if "877.00" in content or ("181" in content and "86" in content and "67.79" in content):
                        matches.append(p)
            except Exception:
                pass

for m in matches:
    print("Match found:", m)
