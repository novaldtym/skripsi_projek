import os

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
buku_path = os.path.join(BASE_DIR, "BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md")

section_17 = """

---

## 17. RESOLUSI PENYEBAB & PERBAIKAN PERMANEN RECAP TRANSAKSI MODEL SKRIPSI (ISOLASI BERSIH 11 TRANSAKSI)

### 17.1 Analisis Akar Masalah (Root Cause Investigation)
Pada evaluasi dashboard tanggal 3 November 2026, ditemukan anomali tampilan pada menu **Recap Transaksi** dan **Akun & Model Registry**:
1. **Penomoran Tidak Wajar (#12 s/d #22):** Tabel transaksi M15 Skripsi menampilkan nomor urut dimulai dari `#12` hingga `#22`, bukan `#1` hingga `#11`.
2. **Riwayat Bertumpuk (22 Trade):** Kartu model historis `Skripsi 65F (v5.2 Live)` mencatat 22 transaksi dengan saldo akhir $504.99 USD, bukannya 11 transaksi historis ($486.18 USD).

**Akar Penyebab Teknis (Root Cause):**
* **Hardcoded Model ID Fallback pada `ensure_trades_synced()` & `get_recent_trade_logs()`:**
  Kode di `Web_Dashboard_Server.py` sebelumnya hanya melakukan pencocokan kaku terhadap ID lama `SKRIPSI-65F-PATHDEP`. Ketika model skripsi baru diaktifkan (`SKRIPSI-65F-REALMACRO`), pengecekan kondisi gagal dan sistem jatuh ke blok `else:`, yang secara default mengarah ke file arsip lama `Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx` dengan `start_date` 29 Oktober 2026.
* **Auto-Sync Berkala Menimpa Data:**
  Akibat fallback tersebut, setiap interval 10–25 detik, bot eksekusi dan server dashboard membaca seluruh transaksi broker Exness (Magic 123242) sejak 29 Oktober dan menyisipkannya kembali ke sheet `Trade Log Skripsi 65F (v5.2)`, sehingga 11 transaksi November (Ticket #2779450047 s/d #2788021306) tertulis sebagai baris ke-13 s/d 23 (Trade #12 s/d #22).
* **Missing Dispatcher pada `sync_live_model_trades()`:**
  Fungsi pembacaan transaksi registry `sync_live_model_trades()` belum memetakan model `SKRIPSI-65F-REALMACRO` dan `PRO-73F-REALMACRO` ke file Excel monolitik masing-masing.

---

### 17.2 Tindakan Korektif & Arsitektur Solusi Permanen

1. **Pembersihan Bersih File Excel Historis:**
   * File arsip [Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx](file:///d:/SKRIPSI%20INFORMATIKA/Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx) dibersihkan dari baris 13 s/d 23. Sheet `Trade Log Skripsi 65F (v5.2)` kini murni berisi 11 trade historis 29–30 Oktober (Saldo $486.18 USD, WR 27.27%).
2. **Penyelarasan Multi-Model Dynamic Dispatching di `Web_Dashboard_Server.py`:**
   * `ensure_trades_synced()`: Menggunakan pemetaan inklusif `if active_skripsi_id in ["SKRIPSI-65F-REALMACRO", "SKRIPSI-65F-PATHDEP"]` yang mengarahkan sinkronisasi ke [Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx](file:///d:/SKRIPSI%20INFORMATIKA/Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx) mulai cutoff 2 November 2026.
   * `get_recent_trade_logs()` & `get_equity_chart_data()`: Mengambil data langsung dari sheet `Trade_History_Skripsi` dan `Trade_History_PRO` pada file monolitik masing-masing.
   * `sync_live_model_trades()`: Menghubungkan langsung registry model Ref 14 dan Ref 15 ke file Excel monolitik aktif.
   * Endpoint `/api/trades`: Dilengkapi filter langsung ke file Excel monolitik tanpa risiko percampuran data.
3. **Penyelarasan Dinamis Bot Eksekusi (`Eksekusi_Otomatis_Trading_Bot.py` & PRO):**
   * Menghilangkan hardcoded `EXCEL_M15_PATH`.
   * Menambahkan fungsi pembaca dinamis `get_skripsi_sync_params()` dan `get_active_pro_config()` yang secara otomatis menyesuaikan target file Excel berdasarkan `active_model_state.json`.

---

### 17.3 Hasil Verifikasi Pengujian Sistem

| Komponen Pengujian | Status Sebelum Perbaikan | Status Pasca-Perbaikan | Keterangan Verifikasi |
| :--- | :---: | :---: | :---: |
| **API `/api/trades?bot_filter=m15_only`** | 22 Trade (#12 s/d #22 campur) | **11 Trade Bersih (#1 s/d #11)** | Tiket #2779450047 s/d #2788021306, Net Profit **+$18.81 USD**, Saldo **$518.81 USD** |
| **API `/api/trades?bot_filter=pro_only`** | Fallback registry lama | **12 Trade Bersih (#1 s/d #12)** | Tiket #2779450135 s/d #2788021488, Net Profit **+$27.02 USD**, Saldo **$527.02 USD** |
| **API `/api/trades?bot_filter=all_unified`** | 22 Trade campur aduk | **23 Trade Terisolasi** | 11 Skripsi + 12 PRO, penomoran terisolasi `#1 s/d #11` dan `#1 s/d #12` di tabel Recap |
| **Registry Model Ref 14 (`SKRIPSI-65F-REALMACRO`)** | 0 Trade / Kosong | **11 Trade Riil Terkoneksi** | Active Skripsi = True, Saldo = $518.81 USD |
| **Registry Model Ref 15 (`PRO-73F-REALMACRO`)** | 0 Trade / Kosong | **12 Trade Riil Terkoneksi** | Active PRO = True, Saldo = $527.02 USD |
| **Arsip Historis v5.2 (`SKRIPSI-65F-OCT23`)** | 22 Trade (Terkontaminasi) | **11 Trade Historis Murni** | Max Row = 12 baris (Header + 11 trade 29-30 Okt) |
"""

with open(buku_path, "a", encoding="utf-8") as f:
    f.write(section_17)

print("Section 17 successfully appended to BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md!")

