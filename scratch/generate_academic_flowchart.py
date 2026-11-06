import os
import matplotlib.pyplot as plt
import matplotlib.patches as patches

os.makedirs(r"d:\SKRIPSI INFORMATIKA\assets", exist_ok=True)
output_path = r"d:\SKRIPSI INFORMATIKA\assets\flowchart_metodologi_dan_ablasi_skripsi.png"

fig = plt.figure(figsize=(16, 11), dpi=200)
ax = fig.add_subplot(111)
ax.set_xlim(0, 100)
ax.set_ylim(0, 100)
ax.axis('off')

# Color Palette (Academic Modern)
c_bg = '#0f172a'
c_card = '#1e293b'
c_card_border = '#334155'
c_blue = '#38bdf8'
c_green = '#4ade80'
c_purple = '#c084fc'
c_amber = '#fbbf24'
c_text_bright = '#f8fafc'
c_text_muted = '#94a3b8'

fig.patch.set_facecolor(c_bg)

# Title Banner
ax.text(50, 96, "KERANGKA METODOLOGI & STUDI ABLASI SKRIPSI INFORMATIKA", 
        fontsize=18, fontweight='bold', color=c_text_bright, ha='center', va='center')
ax.text(50, 93, 'Judul: Penerapan Algoritma LightGBM untuk Prediksi Arah Harga XAUUSD Berbasis MTF, DXY, & Makroekonomi', 
        fontsize=11, color=c_blue, ha='center', va='center')
ax.text(50, 90.5, 'Peneliti: Nouval Ditya Maheswara (NIM: 123230165) | Prodi S1 Teknik Informatika UPN "Veteran" Yogyakarta', 
        fontsize=9.5, color=c_text_muted, ha='center', va='center')

# Function to draw rounded card
def draw_box(x, y, w, h, title, items, color, bg=c_card, border_color=None):
    if border_color is None: border_color = color
    rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.8,rounding_size=1.5", 
                                  facecolor=bg, edgecolor=border_color, linewidth=1.5)
    ax.add_patch(rect)
    ax.text(x + w/2, y + h - 2.5, title, fontsize=10.5, fontweight='bold', color=color, ha='center', va='center')
    curr_y = y + h - 5.5
    for item in items:
        ax.text(x + 1.5, curr_y, "• " + item, fontsize=8.2, color=c_text_bright, ha='left', va='center')
        curr_y -= 2.6

# 1. LAYER 1: DATA INGESTION
draw_box(4, 69, 20, 17, "1. INGESTI DATA MULTIVARIAT", [
    "XAUUSD Intraday M15 (25.000)",
    "Multi-Timeframe H1 & H4",
    "Indeks Dolar AS (DXY M15)",
    "Data Makro D1 & Kalender Berita",
    "Causal Alignment (Shift 1 Bar)"
], c_blue)

# 2. LAYER 2: FEATURE ENGINEERING
draw_box(28, 69, 21, 17, "2. REKAYASA FITUR STASIONER", [
    "Rasio Lilin & Spasial Fibonacci",
    "Swing_Range_Ratio (Stasioner)",
    "Indikator Teknikal (RSI, BB, ADX)",
    "Korelasi Intermarket XAU-DXY",
    "Struktur Aliran Pasar (SMC / MTF)"
], c_green)

# 3. LAYER 3: TARGET FORMULATION
draw_box(53, 69, 20, 17, "3. TARGET FORMULATION (3-CLASS)", [
    "Triple-Barrier Labeling Horizon 5 (75m)",
    "Ambang Profit: +$6.50 (TP 65 pips)",
    "Ambang Resiko: -$6.50 (SL 65 pips)",
    "Kelas 1: BUY Alpha (Sentuh TP)",
    "Kelas 2: SELL Alpha (Sentuh TP)",
    "Kelas 0: Noise / Konsolidasi"
], c_amber)

# 4. LAYER 4: CLASSIFIER LIGHTGBM
draw_box(77, 69, 19, 17, "4. ALGORITMA LIGHTGBM", [
    "Gradient-Based Sampling (GOSS)",
    "Exclusive Feature Bundling (EFB)",
    "Leaf-Wise Splitting (Depth Adaptive)",
    "Regularisasi L1/L2 (Alpha/Lambda)",
    "Kalibrasi Probabilitas Alami"
], c_purple)

# Arrows between top layer boxes
for x_arr in [24.5, 49.5, 73.5]:
    ax.annotate('', xy=(x_arr + 3.2, 77.5), xytext=(x_arr - 0.2, 77.5),
                arrowprops=dict(arrowstyle="->", color=c_blue, lw=2))

# Horizontal dividing bar
ax.plot([4, 96], [64, 64], color=c_card_border, lw=1.5, linestyle='--')
ax.text(50, 65, "▼ INTI PENELITIAN INFORMATIKA: STUDI ABLASI 4 TAHAP (MEMBUKTIKAN EFEK SETIAP VARIABEL) ▼", 
        fontsize=10, fontweight='bold', color=c_amber, ha='center', va='center', backgroundcolor=c_bg)

# 5. LAYER 5: 4-STAGE ABLATION MATRIX
draw_box(4, 38, 20, 22, "MODEL 1: BASELINE M15", [
    "Khusus Fitur Internal M15",
    "Tanpa Bantuan Timeframe Besar",
    "Tanpa Indeks Dolar DXY",
    "Tanpa Data Makroekonomi D1",
    "-----------------------------",
    "Target Hipotesis:",
    "Akurasi ~51-53% (Tinggi Noise)",
    "Membuktikan perlunya MTF"
], c_blue)

draw_box(28, 38, 21, 22, "MODEL 2: M15 + MTF", [
    "Fitur Internal M15",
    "+ Konfirmasi Tren H1 (EMA50)",
    "+ Konfirmasi Tren H4 (EMA50)",
    "Tanpa DXY & Tanpa Makro",
    "-----------------------------",
    "Target Hipotesis:",
    "F1-Score Naik (+3% s/d 5%)",
    "Menyaring sinyal palsu M15"
], c_green)

draw_box(53, 38, 20, 22, "MODEL 3: M15 + MTF + DXY", [
    "Fitur M15 + MTF H1/H4",
    "+ Retur Relatif Emas vs DXY",
    "+ SMT Divergence Intermarket",
    "+ RSI & Support/Resist DXY",
    "-----------------------------",
    "Target Hipotesis:",
    "Precision Naik Signifikan",
    "Korelasi Dolar Memandu Arah"
], c_amber)

draw_box(77, 38, 19, 22, "MODEL 4: FULL PROPOSED", [
    "M15 + MTF + DXY",
    "+ Posisi Rentang Makro D1",
    "+ Jarak Support/Resist D1",
    "+ Jadwal Berita NFP/CPI/FOMC",
    "-----------------------------",
    "Target Hipotesis:",
    "F1-Score Tertinggi (>60%)",
    "Robustness terhadap Shock"
], c_purple)

# Connecting Ablation Stages
for x_arr in [24.5, 49.5, 73.5]:
    ax.annotate('', xy=(x_arr + 3.2, 49), xytext=(x_arr - 0.2, 49),
                arrowprops=dict(arrowstyle="->", color=c_green, lw=2))

# Horizontal dividing bar
ax.plot([4, 96], [33, 33], color=c_card_border, lw=1.5, linestyle='--')
ax.text(50, 34, "▼ EVALUASI AKADEMIS, EXPLAINABLE AI (XAI), & SISTEM PENDUKUNG KEPUTUSAN ▼", 
        fontsize=10, fontweight='bold', color=c_green, ha='center', va='center', backgroundcolor=c_bg)

# 6. LAYER 6: EVALUATION & METRICS
draw_box(4, 6, 28, 23, "METRIK EVALUASI ILMIAH INFORMATIKA", [
    "Akurasi, Macro Precision, Recall, & F1-Score",
    "Kurva ROC-AUC & Precision-Recall Curve",
    "Matriks Konfusi Multiclass (Buy / Sell / Noise)",
    "Brier Score (Ketepatan Kalibrasi Probabilitas)",
    "Cross-Validation Time-Series (Bebas Leakage)",
    "Studi Komparasi Statis vs Dynamic Confidence"
], c_blue)

# 7. LAYER 7: EXPLAINABLE AI (SHAP)
draw_box(36, 6, 28, 23, "EXPLAINABLE AI (SHAP VALUES)", [
    "Analisis Kontribusi Setiap Fitur Secara Transparan",
    "Feature Importance Global (Gain & Split)",
    "SHAP Summary Plot (Mengapa model memilih Buy/Sell)",
    "Membuktikan Apakah DXY & MTF Berperan Dominan",
    "Menjawab Kritik Black-Box dari Penguji Sidang",
    "Visualisasi Ketergantungan Fitur Non-Linear"
], c_purple)

# 8. LAYER 8: USE CASE & DEMO APLIKASI
draw_box(68, 6, 28, 23, "PRODUK AKHIR: DECISION SUPPORT SYSTEM (DSS)", [
    "Aplikasi Demo Web Interaktif (Streamlit / Web UI)",
    "Visualisasi Lilin Real-Time & Probabilitas AI",
    "Display Sinyal Berbobot: Standby / Normal / High-Conv",
    "Panel Penjelasan Keputusan Berbasis SHAP Interaktif",
    "Skenario Backtest & Simulasi Eksekusi 0.01 Lot",
    "Alat Bantu Pengambilan Keputusan Trader/Analis"
], c_green)

# Arrows to bottom layer
ax.annotate('', xy=(18, 29.5), xytext=(18, 37.5), arrowprops=dict(arrowstyle="->", color=c_blue, lw=2))
ax.annotate('', xy=(50, 29.5), xytext=(50, 37.5), arrowprops=dict(arrowstyle="->", color=c_purple, lw=2))
ax.annotate('', xy=(82, 29.5), xytext=(82, 37.5), arrowprops=dict(arrowstyle="->", color=c_green, lw=2))

plt.tight_layout()
plt.savefig(output_path, facecolor=fig.get_facecolor(), edgecolor='none', bbox_inches='tight')
plt.close()
print("Flowchart berhasil dibuat:", output_path)
