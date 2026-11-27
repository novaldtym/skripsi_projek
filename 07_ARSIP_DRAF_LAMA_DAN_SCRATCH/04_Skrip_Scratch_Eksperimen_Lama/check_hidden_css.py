with open("static/style.css", encoding="utf-8") as f:
    content = f.read()

import re
matches = [m.start() for m in re.finditer(r"\.hidden", content)]
print(f"Matches for .hidden in style.css: {len(matches)}")
for m in matches:
    print(content[max(0, m-20):min(len(content), m+100)])
    print("-" * 30)

