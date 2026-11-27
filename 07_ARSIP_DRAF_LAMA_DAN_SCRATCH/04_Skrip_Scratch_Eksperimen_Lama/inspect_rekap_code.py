with open("static/app.js", encoding="utf-8") as f:
    lines = f.readlines()

for i in range(1190, 1310):
    if i < len(lines):
        print(f"{i+1}: {lines[i]}", end="")

