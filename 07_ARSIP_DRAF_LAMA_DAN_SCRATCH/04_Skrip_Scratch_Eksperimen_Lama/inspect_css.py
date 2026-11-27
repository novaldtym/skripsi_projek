with open("static/style.css", encoding="utf-8") as f:
    content = f.read()

import re
for term in ["#main-scroll-area", ".tab-view", "#app-main", "#view-models", "#view-rekap"]:
    matches = [m.start() for m in re.finditer(re.escape(term), content)]
    print(f"Term '{term}': {len(matches)} matches")
    for m in matches[:3]:
        print(content[max(0, m-50):min(len(content), m+200)])
        print("-" * 40)

