import re

for fn in ["static/app.js", "templates/index.html"]:
    with open(fn, encoding="utf-8") as f:
        content = f.read()
    matches = [m.start() for m in re.finditer(r"function switchTab", content)]
    for m in matches:
        print(f"Found switchTab in {fn} at index {m}:")
        print(content[m:m+1200])
        print("="*60)

