with open("static/style.css", encoding="utf-8") as f:
    content = f.read()

import re
matches = [m.start() for m in re.finditer(r"section|tab-view", content)]
print(f"Matches: {len(matches)}")
for m in matches:
    print(content[max(0, m-50):min(len(content), m+150)])
    print("-" * 30)

