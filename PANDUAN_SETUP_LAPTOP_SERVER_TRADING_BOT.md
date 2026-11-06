# PANDUAN LENGKAP SETUP LAPTOP SERVER TRADING BOT (24/7 DEDICATED HOME VPS)
**Solusi Praktis: Mengubah Laptop Spek Rendah (AMD A8 / Celeron, RAM 4GB, HDD) Menjadi Mesin Eksekusi Mandiri 24 Jam yang Dikontrol Penuh dari PC Utama**  
*Dokumen Resmi Operasional & Pemeliharaan Infrastruktur Skripsi Informatika*  
*Pembaruan Terakhir: 05 November 2026*

---

## 1. Konsep Arsitektur: PC Utama sebagai "Control Center", Laptop Tumbal sebagai "Headless Node"

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                   ARSITEKTUR KONTROL JARAK JAUH                                 │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                 │
│   [ PC UTAMA / WORKSTATION ]                                [ LAPTOP TUMBAL (HOME VPS) ]        │
│   (Tempat Meneliti, Coding, Train Model)                   (AMD A8 / Celeron, RAM 4GB, HDD)     │
│   ┌─────────────────────────────────────┐                  ┌──────────────────────────────────┐ │
│   │ • Mengetik Kode & Eksperimen AI     │   Remote Desktop │ • Menjalankan MT5 Exness 24 Jam  │ │
│   │ • Remote Desktop Connection (mstsc) │ ───────────────> │ • Supervisor Watchdog (PID Auto) │ │
│   │ • Network Shared Folder (\\IP_LPT)  │   Transfer File  │ • Bot M15 Skripsi (Port 48901)   │ │
│   │ • Browser Web Dashboard (Port 5000) │ <─────────────── │ • Bot M15 PRO (Port 48903)       │ │
│   │ • BISA DIMATIKAN SETIAP SAAT!       │   SMB / Network  │ • Web Dashboard (Port 5000)      │ │
│   └─────────────────────────────────────┘                  │ • LAYAR MATI / HIDUP 24 JAM      │ │
│                                                            └──────────────────────────────────┘ │
│                                                                      ▲                          │
│                                                                      │ HTTP / Ngrok             │
│                                                            [ HP / SMARTPHONE ]                  │
│                                                            (Pantau PnL & Sinyal di Kasur/Jalan) │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

Dengan sistem ini:
1. **PC Utama Bebas & Aman:** PC utama Anda yang bertenaga besar tidak perlu dipaksa menyala siang malam. Selesai riset, PC utama bisa langsung dimatikan (*Shut Down*), hemat listrik (~Rp 100.000/bulan), dan komponen GPU/CPU awet.
2. **Laptop Berfungsi Seperti VPS Cloud:** Laptop diletakkan di sudut dekat router WiFi, layar ditutup/mati, tanpa keyboard/mouse tambahan, dan bekerja tanpa henti mengumpulkan transaksi forward testing.
3. **Kendali 100% dari PC Utama:** Semua urusan instalasi, transfer file, edit skrip, hingga menyalakan/mematikan bot dilakukan lewat monitor PC Utama menggunakan **Remote Desktop (RDP)** dan **Network Folder Sharing**.

---

## 2. Tahap 1: "Diet" Sistem & Mengakali Spek Laptop (RAM 4GB & HDD Tanpa Biaya)

Penyakit terbesar laptop lawas dengan RAM 4GB dan Harddisk (HDD) adalah **100% Disk Usage** dan **RAM Penuh (Swapping)** yang menyebabkan laptop *freeze* (macet). Lakukan 4 optimasi krusial ini agar Windows berjalan sangat ringan:

### A. Mematikan 3 Layanan Utama Penyebab 100% Disk Usage
1. Di laptop (atau via RDP nanti), tekan `Win + R`, ketik `services.msc`, lalu tekan **Enter**.
2. Cari dan matikan layanan berikut:
   - **Windows Search:** Klik kanan $\to$ *Properties* $\to$ Ubah *Startup type* menjadi **Disabled** $\to$ Klik tombol **Stop**. *(Mencegah HDD mengindeks file terus menerus).*
   - **SysMain (dulu bernama SuperFetch):** Klik kanan $\to$ *Properties* $\to$ Ubah *Startup type* menjadi **Disabled** $\to$ Klik tombol **Stop**. *(Mencegah Windows memuat preload aplikasi ke RAM yang membebani HDD).*
   - **Windows Update:** Klik kanan $\to$ *Properties* $\to$ Ubah *Startup type* menjadi **Disabled** $\to$ Klik tombol **Stop**. *(Mencegah laptop tiba-tiba restart sendiri di tengah jam bursa).*
3. Klik **Apply** dan **OK**.

### B. Mengatur Tampilan Windows ke Performa Maksimal
1. Tekan `Win + R`, ketik `sysdm.cpl`, tekan **Enter**.
2. Masuk ke tab **Advanced** $\to$ pada bagian *Performance*, klik tombol **Settings...**.
3. Pilih opsi radio button: **"Adjust for best performance"** (semua animasi dan efek transparan akan dimatikan).
4. Klik **Apply** $\to$ **OK**.

### C. Mematikan Startup Program yang Tidak Perlu
1. Tekan `Ctrl + Shift + Esc` untuk membuka **Task Manager** $\to$ klik tab **Startup**.
2. Nonaktifkan (*Disable*) semua aplikasi yang tidak berkaitan dengan trading (seperti OneDrive, Cortana, Spotify, Discord, browser update, dll).
3. Hanya sisakan driver audio/touchpad jika ada.

### D. Optimasi MetaTrader 5 (MT5) agar Super Ringan (< 80 MB RAM)
1. Buka MT5 di laptop $\to$ klik menu **Tools** $\to$ **Options** (atau tekan `Ctrl + O`).
2. Masuk ke tab **Charts**:
   - Ubah nilai **Max bars in chart** dari *Unlimited* menjadi **5000** (cukup untuk perhitungan MA dan indikator, menghemat ratusan MB RAM).
3. Masuk ke tab **Events**:
   - Hilangkan centang pada **"Enable"** (mematikan efek suara trading agar CPU AMD A8 tidak terbebani suara).
4. Di area kerja MT5:
   - Tutup jendela **Market Watch** (`Ctrl + M`), jendela **Navigator** (`Ctrl + N`), dan jendela **Toolbox** (`Ctrl + T`) jika sedang tidak dipakai setting.
   - Cukup buka **1 jendela Chart saja** (XAUUSD timeframe M15).

---

## 3. Tahap 2: Setting Laptop Agar Berperilaku Seperti VPS (Hidup 24 Jam Nonstop)

### A. Agar Laptop Tetap Menyala Saat Layar Ditutup (*Lid Closed*)
1. Tekan `Win + R`, ketik `control powercfg.cpl`, tekan **Enter** (*Power Options*).
2. Di bilah menu sebelah kiri, klik **"Choose what closing the lid does"**.
3. Pada baris **When I close the lid**:
   - Kolom *On battery*: pilih **Do nothing**.
   - Kolom *Plugged in*: pilih **Do nothing**.
4. Klik **Save changes**.

> [!IMPORTANT]
> **Tips Sirkulasi Panas Laptop AMD:** Jangan menutup layar laptop sampai rapat 100%. Sisakan celah sekitar 2–3 cm (bisa diganjal benda kecil seperti tutup pulpen di ujung). Prosesor AMD A8 sering membuang hawa hangat melalui sela-sela keyboard. Memberi sedikit ventilasi menjaga suhu laptop tetap stabil di 50°C–60°C.

### B. Mengatur Daya Agar Tidak Pernah Sleep
1. Masih di *Power Options*, klik **"Change plan settings"** pada rencana daya yang aktif.
2. **Turn off the display:** Pilih **1 minute** atau **2 minutes** (agar layar segera padam otomatis saat tidak disentuh untuk menghemat listrik dan menjaga panel LCD awet).
3. **Put the computer to sleep:** Pilih **Never** (baik *On battery* maupun *Plugged in*).
4. Klik **Save changes**.

### C. Perlakuan Baterai (Pencegahan Baterai Kembung)
- **Jika Baterai Tipe Eksternal (Bisa Dicopot dari Luar):** Lepas baterai yang sudah rusak/soak, dan colokkan kabel charger langsung ke listrik. Baterai soak yang terus dialiri arus 24/7 berisiko kembung dan menghasilkan panas berlebih.
- **Jika Baterai Tipe Tanam:** Aktifkan fitur pembatas pengisian daya (*Conservation Mode* di Lenovo Vantage / MyASUS) agar baterai berhenti mengisi di 60%–80%.

---

## 4. Tahap 3: Kendali Penuh & Akses Jarak Jauh dari PC Utama (Tanpa Menyentuh Laptop)

Agar Anda bisa menginstall, memindahkan file, mengedit, dan memantau SEMUA hal dari PC utama:

### A. Mengaktifkan Remote Desktop (RDP) di Laptop
1. Di Laptop, buka **Settings** $\to$ pilih **System** $\to$ klik menu **Remote Desktop** di panel kiri.
2. Geser tombol menjadi **ON** (*Enable Remote Desktop*) $\to$ klik **Confirm**.
3. Cari tahu Alamat IP Lokal Laptop Anda:
   - Buka CMD di laptop, ketik: `ipconfig`
   - Catat baris **IPv4 Address** (contoh IP laptop Anda saat ini: `192.168.0.169`).

### B. Membuka Laptop dari PC Utama via RDP
1. Di PC Utama Anda, tekan `Win + R`, ketik `mstsc`, lalu tekan **Enter**.
2. Masukkan IP laptop (`192.168.0.169`) $\to$ klik **Connect**.
3. Masukkan Username Windows dan Password laptop Anda.
4. **Hasilnya:** Monitor PC Utama Anda sekarang menampilkan layar Desktop laptop secara penuh! Anda bisa mengontrol mouse, menginstall program, dan membuka CMD persis seperti di depan laptop.
5. **Kelebihan Utama RDP:** Ketika Anda menutup jendela RDP (*klik tombol silang X di atas*), **sesi di dalam laptop TIDAK MATI**, melainkan tetap berjalan mandiri di latar belakang!

### C. Mengaktifkan Folder Sharing (SMB) untuk Transfer File Instan
Supaya Anda tidak perlu bolak-balik menggunakan flashdisk saat ada pembaruan model `.pkl` atau file skrip:
1. Di Laptop (bisa dilakukan lewat sesi RDP), buka File Explorer $\to$ klik kanan folder proyek `C:\SKRIPSI_INFORMATIKA` $\to$ pilih **Properties**.
2. Masuk ke tab **Sharing** $\to$ klik tombol **Share...**.
3. Ketik `Everyone` $\to$ klik **Add** $\to$ ubah Permission Level menjadi **Read/Write** $\to$ klik **Share**.
4. Di PC Utama Anda:
   - Buka File Explorer, pada address bar ketik: `\\192.168.0.169\SKRIPSI_INFORMATIKA`
   - Anda sekarang bisa langsung meng-*copy-paste* file model, membaca Excel laporan trading, atau mengedit kode dari PC utama secara langsung!

### D. Alat Sinkronisasi Otomatis 1-Klik (`SYNC_KE_LAPTOP_SERVER.bat`)
Untuk menjawab pertanyaan: *"Kalau saya ganti model baru atau edit kode, apakah laptop otomatis update?"*

Secara bawaan Windows, file tidak berpindah sendiri antar 2 PC terpisah. Namun, kita sudah membuatkan **skrip otomasi 1-klik** di PC Utama:

1. **`SYNC_KE_LAPTOP_SERVER.bat` (Di PC Utama):**
   - Cukup **klik dua kali (*double-click*)** file ini di PC Utama Anda setelah selesai melatih model AI baru atau merapikan kode Python.
   - Menggunakan teknologi `robocopy` ultra-cepat via jaringan WiFi lokal.
   - **Fitur Proteksi Cerdas:** Skrip ini secara otomatis memfilter file dan **TIDAK AKAN** menimpa file Excel laporan trading (`Laporan_Forward_Testing_*.xlsx`) yang sedang dicatat di laptop, sehingga riwayat data trading Anda 100% aman dan tidak pernah reset!
   - Dalam 2–3 detik, file `.pkl` model baru dan skrip Python di laptop langsung tersinkron sempurna.

2. **`TARIK_LAPORAN_DARI_LAPTOP.bat` (Di PC Utama):**
   - Klik file ini kapan saja Anda ingin menyalin file Excel hasil trading terbaru dari laptop ke PC Utama untuk dianalisis, dibuatkan grafik skripsi, atau dicetak ke Bab 4 tanpa mengganggu proses bot di laptop.

3. **Opsi Sinkronisasi Real-Time Tanpa Klik (Syncthing / Git):**
   - **Syncthing (Auto-Sync Instan):** Jika Anda ingin saat file di-*save* di VS Code PC Utama detik itu juga otomatis terkirim ke laptop tanpa klik apa pun, pasang software open-source gratis **Syncthing** di kedua komputer.
   - **Git Private Repo:** Lakukan `git push` dari PC Utama dan `git pull` di laptop.

---

## 5. Tahap 4: Otomasi Penuh (Auto-Start Jika Listrik Padam / Laptop Restart)

Sistem harus bisa bangkit sendiri (*self-healing*) jika listrik rumah sempat padam lalu menyala kembali:

### A. Mematikan Password Login Saat Windows Booting (*Auto-Login*)
1. Di Laptop, tekan `Win + R`, ketik `netplwiz`, tekan **Enter**.
2. Hilangkan centang pada kotak: **"Users must enter a user name and password to use this computer"**.
3. Klik **Apply** $\to$ masukkan password Windows Anda 2 kali $\to$ klik **OK**.
4. Sekarang laptop akan langsung masuk ke Desktop tanpa tertahan di layar kunci saat dinyalakan.

### B. Membuat Skrip Startup Otomatis (`AUTO_START_HEADLESS_SERVER.bat`)
Buat file bernama `AUTO_START_HEADLESS_SERVER.bat` di folder proyek laptop dengan isi:

```bat
@echo off
title STARTUP SERVER TRADING BOT 24 JAM
echo =====================================================================
echo [INFO] Menunggu inisialisasi jaringan dan MT5 (30 detik)...
echo =====================================================================
timeout /t 30 /nobreak

echo [1/3] Menjalankan MetaTrader 5...
start "" "C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
timeout /t 10 /nobreak

echo [2/3] Masuk ke Direktori Proyek...
cd /d "C:\SKRIPSI_INFORMATIKA"

echo [3/3] Menyalakan Supervisor Watchdog AI Trading Bot...
start "SUPERVISOR 24H" python Supervisor_Trading_Bot.py

echo =====================================================================
echo [SUKSES] Seluruh sistem bot aktif di background!
echo =====================================================================
exit
```

### C. Mendaftarkan Skrip ke Folder Startup Windows
1. Tekan `Win + R`, ketik `shell:startup`, tekan **Enter**.
2. Buat *Shortcut* dari file `AUTO_START_HEADLESS_SERVER.bat` dan letakkan di dalam folder *Startup* tersebut.
3. Sekarang, setiap kali laptop menyala atau restart, setelah jeda 30 detik MT5 dan Bot AI akan otomatis berjalan sendiri!

---

## 6. Tahap 5: Prosedur Pemindahan Folder Proyek & Model AI Terkalibrasi (Ref 19 & Ref 20)

### Checklist File yang Dipindahkan ke Laptop (`C:\SKRIPSI_INFORMATIKA`):
- [x] **Model Terkalibrasi Resmi:**
  * `model_m15_skripsi_65f_real_macro_v19.pkl`
  * `model_m15_pro_73f_real_macro_v20.pkl`
- [x] **Skrip Eksekusi Bot & Supervisor:**
  * `Eksekusi_Otomatis_Trading_Bot.py` (Bot Skripsi 65F)
  * `Eksekusi_Otomatis_Trading_Bot_M15_PRO.py` (Bot PRO 73F)
  * `Supervisor_Trading_Bot.py` (Watchdog monitoring 24 jam)
  * `Web_Dashboard_Server.py` (Server Dashboard Port 5000)
  * `real_macro_pipeline.py` (Ekstraksi 65F & 73F Kausal)
- [x] **File Registri & Template:**
  * `models_registry_full.json`
  * `active_model_state.json`
  * Folder `templates/` (Antarmuka Web Dashboard)
- [x] **File Excel Forward Testing Bersih:**
  * `Laporan_Forward_Testing_Skripsi_65F_V19.xlsx` ($500.00 USD, 0 trades)
  * `Laporan_Forward_Testing_PRO_73F_V20.xlsx` ($500.00 USD, 0 trades)

### Perintah Instalasi Library Python di Laptop:
Buka CMD di laptop via RDP:
```bash
pip install pandas numpy lightgbm MetaTrader5 joblib flask openpyxl pytz requests pyyaml
```

---

## 7. Tahap 6: Cara Memantau Bot dari HP Tanpa Membuka Laptop

1. **Pemantauan di Rumah (WiFi Sama):**
   - Buka browser Chrome / Safari di HP.
   - Ketik: `http://192.168.0.169:5000` *(IP laptop server Anda)*.
   - Dashboard telemetri lengkap dengan status AI, lilin countdown, dan grafik saldo langsung tampil live!
2. **Pemantauan di Luar Rumah (Jaringan Seluler):**
   - Jalankan `python Ngrok_Tunnel.py` di laptop.
   - Buka URL publik Ngrok (misal `https://refinish-deduce-feline.ngrok-free.dev`) dari browser HP Anda di mana saja.
   - Anda juga dapat menggunakan aplikasi **Tailscale** di HP dan laptop untuk koneksi privat tanpa batas kuota Ngrok.

---

## 8. Ringkasan Tanya Jawab Operasional (FAQ)

| Pertanyaan | Jawaban Teknis |
| :--- | :--- |
| **Apakah PC Utama boleh saya matikan (*Shut Down*)?** | **Boleh 100%!** Begitu bot berjalan di laptop, PC utama sama sekali tidak memiliki beban proses. Laptop akan bekerja mandiri 24 jam. |
| **Bagaimana kalau saya mau update kode atau mengganti model?** | Tidak perlu ke laptop. Dari PC Utama, buka folder share `\\192.168.1.15\SKRIPSI_INFORMATIKA`, paste file model `.pkl` baru, lalu buka RDP sebentar untuk restart bot via Supervisor. |
| **Bagaimana jika koneksi WiFi rumah sempat putus?** | Skrip bot memiliki fungsi `ensure_mt5_connected()` dan Supervisor yang otomatis mendeteksi koneksi terputus dan melakukan *auto-reconnect* tanpa perlu campur tangan manusia. |
| **Apakah RAM 4GB cukup untuk menjalankan 2 Bot sekaligus?** | **Sangat Cukup!** Dengan debloat Windows (Windows Search & SysMain dimatikan) dan MT5 diset max 5000 bars, total penggunaan RAM Windows + MT5 + 2 Bot Python hanya berkisar **1.6 – 1.9 GB**, menyisakan > 2 GB RAM kosong. |
