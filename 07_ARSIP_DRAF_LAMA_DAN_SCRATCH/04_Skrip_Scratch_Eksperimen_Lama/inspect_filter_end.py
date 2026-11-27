with open("static/app.js", encoding="utf-8") as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if "function filterRecapTable" in l:
        for j in range(i, min(len(lines), i+50)):
            print(f"{j+1}: {lines[j]}", end="")
        break

