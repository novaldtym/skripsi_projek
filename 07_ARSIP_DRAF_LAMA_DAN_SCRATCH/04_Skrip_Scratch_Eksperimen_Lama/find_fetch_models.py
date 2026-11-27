with open("static/app.js", encoding="utf-8") as f:
    content = f.read()

import re
matches = [m.start() for m in re.finditer(r"function fetchModelRegistryData", content)]
for m in matches:
    print(content[m:m+1500])
    print("="*60)

