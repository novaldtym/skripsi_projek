with open("templates/index.html", encoding="utf-8") as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if '</section>' in l:
        print(f"{i+1}: {l.strip()}")

