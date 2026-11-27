with open("templates/index.html", encoding="utf-8") as f:
    lines = f.readlines()

for i in range(1460, 1550):
    print(f"{i+1}: {lines[i]}", end="")

