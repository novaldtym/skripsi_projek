import docx

doc = docx.Document(r"c:\Users\nouval\Downloads\DRAF NASKAH SKRIPSI LENGKAP bersih.docx")

print("=== CHECKING ALL TABLES IN BERSIH.DOCX ===")
for i, tbl in enumerate(doc.tables):
    rows = len(tbl.rows)
    cols = len(tbl.columns)
    print(f"\n--- TABLE {i+1} ({rows}x{cols}) ---")
    for r in range(min(5, rows)):
        row_txt = [c.text.strip().replace("\n", " ") for c in tbl.rows[r].cells]
        print(f"Row {r}: {' | '.join(row_txt[:5])}")

print("\n=== CHECKING BAB IV PNL / METRICS ===")
for idx, p in enumerate(doc.paragraphs):
    if any(k in p.text for k in ["Tabel 4.2", "Tabel 4.3", "Tabel 4.5", "Akurasi", "F1-Score", "Profit Factor", "Drawdown", "Take Profit", "Stop Loss"]):
        if idx >= 550 and idx <= 600:
            print(f"[p.{idx}] {p.text.strip()}")
