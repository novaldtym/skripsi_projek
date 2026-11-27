with open("templates/index.html", encoding="utf-8") as f:
    lines = f.readlines()

for i in range(1450, 1475):
    print(f"{i+1}: {lines[i]}", end="")

