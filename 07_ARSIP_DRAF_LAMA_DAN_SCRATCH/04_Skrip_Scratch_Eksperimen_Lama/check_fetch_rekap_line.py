with open("static/app.js", encoding="utf-8") as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if "fetchRecapTrades" in l:
        print(f"Line {i+1}: {l.strip()}")

