# Panduan Sinkronisasi & Aktivasi Proyek Skripsi di Laptop Lenovo LOQ (`REF-31`)

Panduan ini merangkum **file/folder ringkas yang perlu dibawa ke Laptop LOQ** untuk melanjutkan penulisan draf skripsi dan menjalankan antarmuka demo **Streamlit (`Versi A`)** maupun **Web TradingView (`Versi B`)**, tanpa membawa ratusan MB video, log lama, file `.exe`, atau arsip eksperimen usang.

---

## 1. Apa Saja yang Masuk ke Paket Ringkas Laptop LOQ?

Seluruh bahan penting sudah dirangkum ke dalam satu arsip siap pindah **`PAKET_SINKRON_LAPTOP_LOQ_SKRIPSI_REF31.zip`**:

1. **Penulisan & Acuan Draf Naskah (`01_DOKUMEN_SKRIPSI/` & Acuan Utama):**
   - `01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF NASKAH SKRIPSI LENGKAP bersih.docx` — Naskah utama terbaru (`REF-31`, 61 halaman teraudit).
   - `01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF NASKAH SKRIPSI LENGKAP bersih_BACKUP_PRA_REF31.docx` — Salinan pengaman sebelum sinkronisasi terakhir.
   - `01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/gambar_3_1_flowchart_penelitian.png` & `TEMPLATE RESMI LAPORAN TUGAS AKHIR (REV JULI 2026).dotx`.
   - `DOSSIER_AUDIT_MODEL_SKRIPSI_REF31.md` & `DOSSIER_PERSIAPAN_AUDIT_SKRIPSI_REF31.md` — Rujukan tunggal seluruh angka resmi Bab I–V (`Sim C`, `56.670` bar, `5K OOS`, `20K WFA`, `LODO`, `Permutasi p = 0,0202`).
   - `BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md` & `Presentasi_Sidang_Skripsi_Informatika_Nouval.pptx`.
   - `.agents/skills/pedoman-skripsi-upn/` & `.agents/rules/anti-leakage-audit.md` — Agar asisten/IDE di Laptop LOQ langsung mengikuti aturan penulisan UPNVY dan anti-leakage.
2. **Rekap Data Bab IV Ringkas (`02_Data_Rekap_Bab_IV/`):**
   - `03_Rekap_Performa_Lengkap_Bab_IV_REF31.xlsx` (16 sheet tabel & trade log) serta folder `csv_tabel_bab4/` (`Tabel 4.1–4.6`, feature gain 67 fitur, permutasi).
3. **Demo Streamlit & Engine 67 Fitur (`demo_sempro/` + Engine Akar):**
   - `demo_sempro/app_streamlit.py`, `demo_sempro/app_web_tv.py`, `demo_sempro/sempro_core.py`, `demo_sempro/templates/demo.html`.
   - 5 berkas sampel uji siap pakai (`demo_sempro/sample_packets/*.csv`) — **berjalan 100% offline tanpa perlu MetaTrader 5**.
   - Bobot model `.pkl`: `demo_sempro/model_skripsi_ref31_canonical_5k.pkl` dan `model_m15_skripsi_v31.pkl`.
   - Modul fitur kausal: `ref31_engine.py`, `real_macro_pipeline.py`, `ref29_pro_engine.py`.
   - Launcher & installer cepat: `JALANKAN_DEMO_VERSI_A_STREAMLIT.bat`, `JALANKAN_DEMO_VERSI_B_WEB_TRADINGVIEW.bat`, `SETUP_ENV_LAPTOP_LOQ.bat`, dan `requirements_loq.txt`.

> **Yang sengaja TIDAK dibawa agar ringkas:** Folder `Video belajar/` (`.mp4`), berkas log `*.log` (`>150 MB`), `*.exe`, `build/`, `dist/`, folder karantina lama (`06_KARANTINA_*`), serta data mentah besar `56K/26 MB` `.csv.gz` (karena sampel demo sudah disiapkan di `sample_packets/` dan angka rekap lengkap sudah ada di `.xlsx`).

---

## 2. Dua Cara Memindahkan ke Laptop LOQ

### Opsi A — Pindah Cepat via File `.ZIP` (Paling Praktis, Tidak Butuh Konfigurasi Git)
1. Salin berkas `PAKET_SINKRON_LAPTOP_LOQ_SKRIPSI_REF31.zip` ke Laptop LOQ (lewat Flashdisk / Google Drive / WhatsApp Dokumen / Local Send).
2. Klik kanan file `.zip` $\rightarrow$ **Extract All...** misalnya ke `D:\SKRIPSI_LOQ\` (hindari path yang terlalu dalam).

### Opsi B — Sinkronisasi via GitHub (`git clone` / `git pull`)
Jika di Laptop LOQ sudah terpasang Git:
- Pertama kali di LOQ:
  ```powershell
  git clone https://github.com/novaldtym/skripsi_projek.git "D:\SKRIPSI INFORMATIKA"
  ```
- Jika folder repo sudah ada di LOQ dan ingin menarik pembaruan terbaru:
  ```powershell
  cd "D:\SKRIPSI INFORMATIKA"
  git pull origin main
  ```

---

## 3. Cara Instalasi & Mengaktifkan Streamlit di Laptop LOQ

### Syarat Awal
- Pastikan **Python 3.10 – 3.13 (64-bit)** sudah terpasang di Laptop LOQ (centang **"Add python.exe to PATH"** saat menginstal Python dari `python.org`).

### Langkah 1 — Pasang Library (Cukup Sekali Saja)
**Cara Otomatis (Disarankan):**
1. Buka folder hasil ekstrak di File Explorer.
2. Klik dua kali **`SETUP_ENV_LAPTOP_LOQ.bat`**.
3. Skrip ini akan otomatis membuat environment terisolasi `.venv` dan menginstal `requirements_loq.txt` (`streamlit`, `plotly`, `pandas`, `numpy`, `lightgbm`, `joblib`, `scikit-learn`, `flask`, `openpyxl`, `python-docx`).

**Atau Cara Manual di PowerShell / Terminal:**
```powershell
cd D:\SKRIPSI_LOQ
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements_loq.txt
```
*(Catatan opsional: Jika suatu saat Laptop LOQ juga dipakai menjalankan MT5 Exness untuk fitur "Live Snapshot MetaTrader 5", tambahkan `pip install MetaTrader5`.)*

### Langkah 2 — Menyalakan Aplikasi Demo Streamlit
1. Klik dua kali **`JALANKAN_DEMO_VERSI_A_STREAMLIT.bat`** (atau jalankan di terminal: `.\.venv\Scripts\python.exe -m streamlit run demo_sempro\app_streamlit.py --server.port 8501`).
2. Browser akan otomatis terbuka ke **`http://localhost:8501`**.
3. Pada mode offline di Laptop LOQ, pilih sumber data **Paket Sampel CSV Kanonikal (Offline)** atau **Upload File CSV Sendiri** untuk menguji inferensi `BUY / SELL / STANDBY`, *Replay 48 Bar ke TP/SL*, grafik **TreeSHAP Lokal**, dan rekap **Bab IV**.

*(Ingin mencoba antarmuka TradingView Chart? Klik dua kali **`JALANKAN_DEMO_VERSI_B_WEB_TRADINGVIEW.bat`** $\rightarrow$ buka **`http://127.0.0.1:5050`**.)*
