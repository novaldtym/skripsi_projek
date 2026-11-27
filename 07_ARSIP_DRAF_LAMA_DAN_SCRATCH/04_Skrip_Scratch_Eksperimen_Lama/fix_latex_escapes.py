import os

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
buku_path = os.path.join(BASE_DIR, "BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md")

with open(buku_path, "r", encoding="utf-8") as f:
    text = f.read()

text = text.replace("\text{ USD}", "\\text{ USD}")
text = text.replace("\text{ Trades}", "\\text{ Trades}")
text = text.replace("\text{ Minggu}", "\\text{ Minggu}")
text = text.replace("\text{Win}", "\\text{Win}")
text = text.replace("\text{Loss}", "\\text{Loss}")
text = text.replace("\times", "\\times")

with open(buku_path, "w", encoding="utf-8") as f:
    f.write(text)

print("Markdown syntax fixed cleanly!")
