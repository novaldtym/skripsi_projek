with open("templates/index.html", encoding="utf-8") as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if any(k in line for k in ["view-", "data-view", "data-tab", "nav-item", "Akun & Model", "Recap Transaksi"]):
        print(f"{i+1}: {line.strip()[:100]}")

