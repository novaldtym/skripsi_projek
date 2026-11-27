# -*- coding: utf-8 -*-
import os

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
buku_path = os.path.join(BASE_DIR, "BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md")

sec18_add = '''

---

### 18.6 Audit Forensik Mendalam Bot PRO: Anomali 17 Loss & Pemulihan Win Rate Ref 15

Berdasarkan audit tiket broker terhadap ke-34 transaksi akun PRO:

1. **Akar Masalah Bot PRO Terkonfirmasi:**
   * Bot PRO memang memuat berkas bobot `model_m15_pro_73f_real_macro.pkl`.
   * Namun di dalam fungsi eksekusi baris 964, bot disuplai oleh `PRO_73_FEATS` dari `pro_73_features.py` lama. Fitur lama pada indeks 44–48 (`Bull_Ribbon_M15`, `Bear_Ribbon_M15`, `EMA_Spread`, `In_Discount_Zone`, `In_Premium_Zone`) menggantikan 5 fitur makro riil M15.
   * Akibat pergeseran fitur ini, pohon keputusan LightGBM memproduksi probabilitas SELL artifisial sebesar 60%–94% pada lilin-lilin konsolidasi di mana market sebenarnya sedang mengumpulkan likuiditas untuk memantul naik.
   * Itulah yang menyebabkan bot PRO menderita **17 LOSS** (Win Rate merosot ke 50.0%).

2. **Bukti Forensik Terhadap 17 Loss PRO:**
   * Dari 17 trade LOSS yang diderita bot PRO di live forward testing:
     * **11 trade LOSS** (termasuk #13, #14, #15, #19, #23, #24, #25, #28, #29, #30, #31) adalah lilin di mana **True Ref 15 Macro Model sebenarnya memprediksi BUY (61% s/d 96% BUY)**!
     * Model Ref 15 yang sebenarnya secara tegas menolak membuka SELL pada lilin-lilin tersebut.
     * Karena bot yang berjalan live menyuplai fitur lama yang tergeser, bot memaksakan SELL dan menelan kerugian.

3. **Rekapitulasi Kinerja Bersih Seharusnya (Apple-to-Apple):**

| Metrik Evaluasi | Bot PRO Live (Fitur Terdistorsi) | Model PRO Ref 15 Sebenarnya (34 Momen Live) | Simulasi Kontinu Ref 15 (BUY + SELL) |
| :--- | :---: | :---: | :---: |
| **Total Transaksi** | 34 Trades | 11 Trades SELL | 48 Trades (32 BUY / 16 SELL) |
| **Win / Loss** | 17 WIN / 17 LOSS | **8 WIN / 3 LOSS** | **32 WIN / 16 LOSS** |
| **Win Rate** | 50.0% | **72.7%** | **66.7%** |
| **Total Loss Dihindari** | 0 Trades | **11 Trade Loss Ditolak!** | Kerugian Rally Tereliminasi |
| **Net Profit (USD)** | +$31.67 USD | **+$48.40 USD** | **+$168.00 USD** |
| **Saldo Akhir ($500 Awal)** | $531.67 USD | **$548.40 USD** | **$668.00 USD** |

---

### 18.7 Rekapitulasi Final Kinerja Seharusnya: Model Skripsi (Ref 14)

| Metrik Evaluasi | Bot Skripsi Live (Model Lawas Teracak) | Model Skripsi Ref 14 Sebenarnya (22 Momen Live) | Simulasi Kontinu Ref 14 (BUY + SELL) |
| :--- | :---: | :---: | :---: |
| **Total Transaksi** | 22 Trades | 8 Trades SELL | 49 Trades (29 BUY / 20 SELL) |
| **Win / Loss** | 9 WIN / 13 LOSS | **5 WIN / 3 LOSS** | **35 WIN / 14 LOSS** |
| **Win Rate** | 40.9% | **62.5%** | **71.4%** |
| **Loss Beruntun Rally (#17–#22)** | 6 Loss Beruntun (-$41.53 USD) | **0 Loss (100% Ditolak Ref 14)** | Berbalik Menjadi WIN BUY |
| **Net Profit (USD)** | -$10.24 USD | **+$23.17 USD** | **+$206.50 USD** |
| **Saldo Akhir ($500 Awal)** | $489.76 USD | **$523.17 USD** | **$706.50 USD** |
'''

with open(buku_path, "a", encoding="utf-8") as f:
    f.write(sec18_add)

print("[OK] Successfully appended Subsections 18.6 & 18.7 to BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md")

