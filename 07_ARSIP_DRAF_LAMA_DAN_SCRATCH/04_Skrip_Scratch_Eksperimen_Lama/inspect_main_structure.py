with open("templates/index.html", encoding="utf-8") as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'id="main-scroll-area"' in l or '<main' in l or 'id="view-dashboard"' in l or 'id="view-models"' in l or 'id="view-rekap"' in l:
        print(f"{i+1}: {l.strip()[:100]}")

