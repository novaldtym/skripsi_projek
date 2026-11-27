# -*- coding: utf-8 -*-
r"""
Membangun paket ringkas siap pindah ke Laptop Lenovo LOQ:
  d:\SKRIPSI INFORMATIKA\PAKET_SINKRON_LAPTOP_LOQ_SKRIPSI_REF31.zip
Berisi naskah skripsi final, dossier/buku besar acuan, rekap tabel Bab IV,
skill pedoman UPN, engine 67 fitur, model .pkl, Demo Streamlit + Web TV,
launcher otomatis (.venv aware), requirements_loq.txt, dan panduan aktivasi.
"""
import os
import shutil
import zipfile

BASE = r"d:\SKRIPSI INFORMATIKA"
STAGE = os.path.join(BASE, "PAKET_SINKRON_LAPTOP_LOQ_SKRIPSI_REF31")
OUT_ZIP = os.path.join(BASE, "PAKET_SINKRON_LAPTOP_LOQ_SKRIPSI_REF31.zip")
AUDIT_CSV_DIR = os.path.join(BASE, "PAKET_AUDIT_SKRIPSI_REF31_NOUVAL_123230165", "02_Data_Uji_Dan_Rekap_Performa")


def copy_file(rel_src, rel_dst=None):
    src = os.path.join(BASE, rel_src)
    dst = os.path.join(STAGE, rel_dst or rel_src)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


def main():
    if os.path.exists(STAGE):
        shutil.rmtree(STAGE)
    if os.path.exists(OUT_ZIP):
        os.remove(OUT_ZIP)
    os.makedirs(STAGE, exist_ok=True)

    # 1. Naskah utama, backup aman, template, flowchart, presentasi, panduan & skill UPN
    files_to_copy = [
        r"01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP bersih.docx",
        r"01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP bersih_BACKUP_PRA_REF31.docx",
        r"01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\gambar_3_1_flowchart_penelitian.png",
        r"01_DOKUMEN_SKRIPSI\PANDUAN_DAN_BENTENG_ILMIAH_SIDANG_SKRIPSI.pdf",
        r"TEMPLATE RESMI LAPORAN TUGAS AKHIR (REV JULI 2026).dotx",
        r"Presentasi_Sidang_Skripsi_Informatika_Nouval.pptx",
        r"DOSSIER_AUDIT_MODEL_SKRIPSI_REF31.md",
        r"DOSSIER_PERSIAPAN_AUDIT_SKRIPSI_REF31.md",
        r"REKAP_PENYESUAIAN_DRAF_BERSIH_REF31.md",
        r"BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md",
        r"PANDUAN_SINKRON_DAN_AKTIFKAN_DI_LOQ.md",
        r"requirements_loq.txt",
        r".agents\skills\pedoman-skripsi-upn\SKILL.md",
        r".agents\rules\anti-leakage-audit.md",
        # 2. Engine & Model .pkl
        r"ref31_engine.py",
        r"real_macro_pipeline.py",
        r"ref29_pro_engine.py",
        r"model_m15_skripsi_v31.pkl",
        # 3. Aplikasi Demo Streamlit & Web TradingView + sampel CSV offline
        r"demo_sempro\app_streamlit.py",
        r"demo_sempro\app_web_tv.py",
        r"demo_sempro\sempro_core.py",
        r"demo_sempro\model_skripsi_ref31_canonical_5k.pkl",
        r"demo_sempro\templates\demo.html",
    ]
    for f in files_to_copy:
        copy_file(f)

    # Copy 5 sample packets CSV
    smp_src = os.path.join(BASE, "demo_sempro", "sample_packets")
    for fn in sorted(os.listdir(smp_src)):
        if fn.endswith(".csv"):
            copy_file(os.path.join("demo_sempro", "sample_packets", fn))

    # 4. Ringkasan Data Bab IV (Excel + CSV tabel, tanpa raw_data 26MB)
    dst_rekap = os.path.join(STAGE, "02_Data_Rekap_Bab_IV")
    os.makedirs(os.path.join(dst_rekap, "csv_tabel_bab4"), exist_ok=True)
    shutil.copy2(
        os.path.join(AUDIT_CSV_DIR, "03_Rekap_Performa_Lengkap_Bab_IV_REF31.xlsx"),
        os.path.join(dst_rekap, "03_Rekap_Performa_Lengkap_Bab_IV_REF31.xlsx"),
    )
    csv_src = os.path.join(AUDIT_CSV_DIR, "csv_tabel_bab4")
    for fn in sorted(os.listdir(csv_src)):
        if fn.endswith(".csv"):
            shutil.copy2(os.path.join(csv_src, fn), os.path.join(dst_rekap, "csv_tabel_bab4", fn))

    # 5. Bat files khusus LOQ (.venv-aware + setup installer 1-klik)
    setup_bat = """@echo off
cd /d "%~dp0"
echo === Setup Environment Python Skripsi + Streamlit untuk Laptop LOQ ===
where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python tidak ditemukan di PATH! Silakan install Python 3.11+ lalu centang "Add to PATH".
    pause
    exit /b 1
)
if not exist ".venv\\Scripts\\python.exe" (
    echo [1/3] Membuat virtual environment .venv...
    python -m venv .venv
)
echo [2/3] Memperbarui pip...
".venv\\Scripts\\python.exe" -m pip install --upgrade pip
echo [3/3] Menginstal library dari requirements_loq.txt...
".venv\\Scripts\\pip.exe" install -r requirements_loq.txt
if errorlevel 1 (
    echo [ERROR] Instalasi gagal. Periksa koneksi internet dan ulangi.
    pause
    exit /b 1
)
echo.
echo [SELESAI] Environment siap! Sekarang klik dua kali JALANKAN_DEMO_VERSI_A_STREAMLIT.bat
pause
"""
    with open(os.path.join(STAGE, "SETUP_ENV_LAPTOP_LOQ.bat"), "w", encoding="utf-8") as f:
        f.write(setup_bat)

    bat_a = """@echo off
cd /d "%~dp0"
echo Menyalakan Demo Sempro Versi A (Streamlit + Plotly)...
start "" http://localhost:8501
if exist ".venv\\Scripts\\python.exe" (
    ".venv\\Scripts\\python.exe" -m streamlit run demo_sempro\\app_streamlit.py --server.port 8501 --server.headless true
) else (
    python -m streamlit run demo_sempro\\app_streamlit.py --server.port 8501 --server.headless true
)
pause
"""
    with open(os.path.join(STAGE, "JALANKAN_DEMO_VERSI_A_STREAMLIT.bat"), "w", encoding="utf-8") as f:
        f.write(bat_a)

    bat_b = """@echo off
cd /d "%~dp0"
echo Menyalakan Demo Sempro Versi B (Flask + TradingView Lightweight Charts)...
start "" http://127.0.0.1:5050
if exist ".venv\\Scripts\\python.exe" (
    ".venv\\Scripts\\python.exe" demo_sempro\\app_web_tv.py
) else (
    python demo_sempro\\app_web_tv.py
)
pause
"""
    with open(os.path.join(STAGE, "JALANKAN_DEMO_VERSI_B_WEB_TRADINGVIEW.bat"), "w", encoding="utf-8") as f:
        f.write(bat_b)

    # 6. Compress into compact ZIP
    with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for r, _, fs in os.walk(STAGE):
            for fn in sorted(fs):
                ap = os.path.join(r, fn)
                zf.write(ap, os.path.relpath(ap, STAGE))

    bad = zipfile.ZipFile(OUT_ZIP).testzip()
    mb = os.path.getsize(OUT_ZIP) / 1048576.0
    n_files = len(zipfile.ZipFile(OUT_ZIP).namelist())
    print(f"LOQ ZIP READY: {OUT_ZIP} | {mb:.2f} MB | {n_files} files | testzip={bad}")


if __name__ == "__main__":
    main()
