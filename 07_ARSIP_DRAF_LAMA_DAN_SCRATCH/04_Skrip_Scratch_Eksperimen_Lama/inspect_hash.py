with open("static/app.js", encoding="utf-8") as f:
    content = f.read()

import re
matches = [m.start() for m in re.finditer(r"hash", content)]
for m in matches:
    print(content[max(0, m-50):min(len(content), m+150)])
    print("-" * 40)

