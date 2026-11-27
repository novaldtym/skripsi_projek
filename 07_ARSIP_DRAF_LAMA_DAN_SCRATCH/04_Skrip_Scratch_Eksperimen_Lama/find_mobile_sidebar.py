with open("static/app.js", encoding="utf-8") as f:
    content = f.read()

import re
matches = [m.start() for m in re.finditer(r"function closeMobileSidebar", content)]
for m in matches:
    print(content[m:m+500])
    print("="*60)

