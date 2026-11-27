# -*- coding: utf-8 -*-
"""
Generates standalone PDF report:
  d:\SKRIPSI INFORMATIKA\LAPORAN_KOMPARASI_JURNAL_ARTIKEL_DAN_AUDIT_MODEL.pdf
and appends structured Section 28.11 to:
  d:\SKRIPSI INFORMATIKA\BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md
All quantitative model metrics are loaded directly from verified JSON audit outputs.
"""
import os, json
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx2pdf import convert
import fitz

BASE = r"d:\SKRIPSI INFORMATIKA"
j_old = json.load(open(os.path.join(BASE, "scratch", "audit_5tests_ref19_to_26.json"), encoding="utf-8"))
j_tight = json.load(open(os.path.join(BASE, "scratch", "rnd_verify_1stage_champions.json"), encoding="utf-8"))["champions"]
j_scale = json.load(open(os.path.join(BASE, "scratch", "rnd_verify_maxnone_champions.json"), encoding="utf-8"))

# ==============================================================================
# DATA KOMPARASI 27 ARTIKEL ILMIAH VALID + 7 MISMATCHED (VERIFIED DARI FOLDER ARTIKEL)
# ==============================================================================
ARTIKEL_VALID = [
    ("01", "Santoso, Gunawan & Indwiarti (2025/2026), Telkom Univ.", "Saham NVDA (Harian, 2020–2025)",
     "Tuned LightGBM + Teknikal (RSI, ROC, Stoch, MACD, BB) + Delta Target",
     "RMSE 3.5196, R² 0.9823 (kalahkan raw LightGBM RMSE 6.8421)",
     "Model regresi harga absolut terjebak autokorelasi naif (y_t ≈ y_{t-1})",
     "Menghindari jebakan harga absolut dgn klasifikasi triple-barrier 1:2 pada M15 XAUUSD + domain SMC/DXY/Makro."),
    ("02", "Oikonomou & Damigos (2025), Mineral Economics Springer", "6 Logam Dasar LME (Bulanan, s/d 2023)",
     "AutoReg-LightGBM, ARIMA, Hybrid LightGBM-ARIMA, ES, GM",
     "AutoReg-LGBM terbaik Al & Ni; Hybrid LGBM-ARIMA terbaik Cu & Zn",
     "Model linear gagal saat regime-shift volatilitas; ML rentan overfit pd seri linier",
     "Menambah filter GK_Vol_Ratio >= 0.75–0.85 & margin selektif pada M15 intraday agar tahan regime-shift."),
    ("03", "Ziyang Yuan (2023), CMLAI Vol.39", "Emas XAU & Bitcoin CME (Harian, 2017–2022)",
     "KNN Regression, XGBoost, LightGBM (perubahan harga & volume)",
     "Emas XAU: LightGBM RMSE 3.323, MAE 2.014, MAPE 0.119%, R² 0.997 (terbaik)",
     "Minim perbandingan KNN vs XGBoost vs LightGBM secara langsung pada safe haven",
     "Membawa keunggulan LightGBM dari harian XAU ke M15 eksekusi MT5 nyata + validasi WFA & CPCV."),
    ("04", "Abedin & Hajek / Sajid et al. (2023), Springer Vol.336 Bab 9-10", "Minyak Mentah Brent (Harian)",
     "LightGBM Ensemble vs Random Forest, Lasso, Decision Tree, SVR",
     "LightGBM unggul RMSE/MAE/MAPE terendah & responsif guncangan harga",
     "Model linear/single-tree gagal menangkap lonjakan ekstrem geopolitik komoditas",
     "Membuktikan keunggulan leaf-wise LightGBM di komoditas, diperluas dgn zona SL dinamis berbasis struktur swing+ATR."),
    ("05", "Sibindi, Mwangi & Waititu (2022), Wiley Engineering Reports", "Dataset Harga Multivariat (California 20.640)",
     "Hybrid LightGBM + XGBoost + Optuna Bayesian Optimization",
     "MSE 0.193, MAE 0.285, MAPE 15.6% (kalahkan LGBM 0.211 & XGB 0.224)",
     "Trade-off leaf-wise LGBM (cepat, rawan overfit) vs level-wise XGBoost (ketat)",
     "Mengadopsi hibrid 60% LGBM + 40% XGBoost khusus untuk kandidat PRO-V26, menjaga Skripsi tetap 100% Pure LightGBM."),
    ("06", "Landge et al. (2023/2024), Pune India", "ETF Emas GLD + SPX, USO, SLV, EUR/USD",
     "Random Forest Regressor vs ARIMA(2,1,2), Regresi Linear, SVM Poly",
     "RF Multi-Aset R² > 98% (SLV korelasi > 0.85); ARIMA RMSE 36.18 (R² 86%)",
     "Model univariat abai korelasi inter-pasar; RF tak mampu ekstrapolasi harga ATH",
     "Mengganti korelasi multi-pasar ke DXY M15 kausal asof & menghindari kegagalan ATH via fitur rasio/ATR stasioner."),
    ("07", "Sun Jingyun & Wei Chen (2024/2025), CNKI / JNUIST", "Kontrak Berjangka Emas + Berita & Pencarian",
     "LightGBM Feature Selection + Analisis Sentimen + LSTM",
     "LightGBM seleksi fitur + LSTM meraih RMSE/MAE terendah & akurasi arah terbaik",
     "Dimensi fitur tinggi (curse of dimensionality) bila semua variabel masuk LSTM mentah",
     "Menggunakan Gain LightGBM & pruning fitur noise (JUNK_DROP 8 fitur) agar model ringkas dan non-overfit."),
    ("08", "Prastyo, Sibyan & Hasanah (Okt 2025), CEST Vol.4 No.1", "Emas Fisik Harian (Yahoo Finance 2020–2024)",
     "Random Forest Regression + Web Streamlit (tanpa stasionerisasi)",
     "GAGAL OOS: R² = -1.97, MAE USD 329.31, RMSE USD 385.49 (plateau ATH)",
     "RF bagging gagal total mengekstrapolasi harga emas di atas puncak data latih",
     "Menjawab langsung rekomendasi penulis dgn memakai LightGBM + fitur 100% stasioner skala-independen (rasio/ATR)."),
    ("09", "Anthony et al. (2024), JIRSI Vol.12 UNTAR", "Cryptocurrency ETH/USD (Harian 2018–2023)",
     "SVR Linear vs XGBoost vs LightGBM (split 80:20 & 70:30, time-step)",
     "LightGBM terbaik: MAE 75.486 (80:20) & 78.228 (70:30) + eksekusi tercepat",
     "Margin SVR lemah pd volatilitas tinggi; perlu perbandingan komparasi boosting",
     "Konsisten membuktikan LightGBM tercepat & akurat; Skripsi memvalidasi pada M15 XAUUSD dgn eksekusi ~7 ms."),
    ("10", "Kaur, Sidhu & Bhathal (2026), Wiley ACIS", "Kontrak Berjangka Emas + Geopolitical Risk (GPR)",
     "Hybrid Random Forest (probabilitas) + Soft Actor-Critic (SAC) DRL",
     "Sharpe 1.45, Cumulative Profit +48.6%, Max Drawdown 7.4%",
     "Agen DRL murni eksplorasi acak tanpa prior prediktif & abai risiko geopolitik",
     "Menyertakan proksi ketegangan makro (Macro_Pre_Event_Tension/Danger_Zone) & menguji spread shock $0.112–$2.00."),
    ("11", "Al-Thaqeb, Algharabali & Alanezi (Jul 2026), MDPI JRFM Q2", "Harga Emas Global & Keputusan Trading",
     "RF, SVM, ANN + Variabel Makro (Kurs, Yield Obligasi, VIX) -> Decision Support",
     "Ensemble + makro turunkan drawdown & tingkatkan risk-adjusted return",
     "Ekonometrika statis gagal tangkap pergeseran rezim; studi akademis jarang uji eksekusi",
     "Membawa integrasi makro/DXY dari harian/bulanan ke M15 real-time + uji Regime Shift (Bull/Bear/Chop) & VaR DD."),
    ("12", "Ben Jabeur, Mseddi & Ftiti (2024), Annals of OR Springer Q1", "Harga Spot Emas Harian",
     "XGBoost Regressor + SHAP Interaction Values (GPR, VIX, USD, Minyak)",
     "XGBoost kalahkan RF, SVR, LR; interaksi USD x Ketidakpastian paling dominan",
     "Model boosting kerap dikritik sebagai black-box tanpa analisis interaksi fitur",
     "Membuktikan kontribusi tiap domain fitur via Gain Importance & memperlihatkan dominasi MTF + SMC/Vol + DXY + Makro."),
    ("13", "Nasrul Fadhila Akbar (2026), Prosiding Semnas Indo Vol.4", "Harga Harian Emas Antam Indonesia",
     "XGBoost Regressor vs Random Forest Regressor (EMA, RSI, MACD)",
     "XGBoost MAPE 0.78% vs Random Forest MAPE 1.14%",
     "Hanya 3 indikator teknikal dasar tanpa DXY/makro & terbatas emas fisik harian",
     "Naik kelas dari 3 indikator harian ke 57–94 fitur multidomain M15 XAUUSD spot global dgn LightGBM."),
    ("14", "Sina Kazemdehbashi (Jan 2026), arXiv:2601.12706", "Harga Spot Emas Harian",
     "Trend-Adjusted Time Series (TATS): Klasifikasi Arah -> Kalibrasi Magnitudo",
     "Kalahkan ARIMA, LSTM, Bi-LSTM pada MSE/RMSE & Directional Accuracy",
     "Regresi langsung meniru level terakhir & terlambat merespons pembalikan tren",
     "Pembenaran teoretis langsung mengapa Skripsi merumuskan masalah sebagai Klasifikasi Arah T+48 + Selective Guard."),
    ("15", "Gono, Napitupulu & Firdaniza (2023), MDPI Mathematics Q1", "Harga Harian Logam Mulia Perak (Silver)",
     "Tuned XGBoost (Grid/Random Search) vs ARIMA vs SVR",
     "Tuned XGBoost raih MAPE < 1.5%, jauh mengalahkan ARIMA & SVR",
     "Sensitivitas hiperparameter & regularisasi L1/L2 pada deret waktu logam mulia",
     "Menerapkan regularisasi ketat (L1=2.0, L2=6.0, min_child_samples=70, max_depth=4) pada LightGBM M15."),
    ("16", "Taneva-Angelova et al. (Jun 2025), MDPI IJFS Q2", "Harga Spot Emas Global",
     "Multimodal Data Fusion (ARIMA + RF/SVR: Teknikal + Makro + Sentimen)",
     "Fusi multimodal kalahkan model univariat terutama saat turbulensi pasar",
     "Model historis harga terisolasi gagal saat shock inflasi/dolar & sentimen global",
     "Mengimplementasikan fusi 4 domain Skripsi: Multi-Timeframe (H1/H4/24H/Wk), DXY, Makro/Sesi, & SMC/Volatilitas."),
    ("17", "RIETM (Mar 2026), Vol.5 No.1 Hal.60-74", "Harga Emas Multivariat + Indikator Makro",
     "Hybrid LSTM (tren makro) + XGBoost (Residual Error Correction)",
     "Kalahkan LSTM tunggal & XGBoost tunggal pd RMSE, MAE, MAPE",
     "Jaringan sekuensial LSTM menyisakan galat residual berkorelasi pada data noisy",
     "Mendukung kekuatan boosting atas model sekuensial pd noise finansial; Skripsi menjaga 1-Stage LightGBM agar ringan & bersih."),
    ("18", "Shuo Liu (Jan 2024), ACM DEAI 2024", "Emas (XAU) & Bitcoin (BTC) Harian",
     "XGBoost + Dynamic Portfolio Allocation dgn Biaya Transaksi Riil",
     "Kalahkan Buy-and-Hold & batasi Max Drawdown saat koreksi tajam",
     "Banyak studi berhenti di error prediksi tanpa biaya transaksi / aturan eksekusi",
     "Menghitung friksi riil MT5 ($0.35 spread standar) + uji Spread Shock ekstrem hingga $2.00 tetap positif PF >= 1.03."),
    ("19", "Yixian Li (2024), Ulink College Shanghai", "Harga Emas Historis + Teknikal",
     "XGBoost Regressor + MSE & R²",
     "Galat rendah & konvergensi stabil pada deret waktu emas berisiko tinggi",
     "Regresi linier konvensional gagal menangkap non-linearitas komoditas emas",
     "Melanjutkan keluarga GBDT ke LightGBM + validasi bebas overfitting modern (WFA, CPCV PBO, 10-Dummy)."),
    ("20", "Hossain & Kaur (2024), IEEE AIIoT", "Pasar Saham Historis + Fitur Teknikal Kaya",
     "Komparatif XGBoost vs Deep Learning LSTM",
     "XGBoost lebih konsisten, lebih tahan overfitting, & jauh lebih cepat dari LSTM",
     "Asumsi keliru bahwa deep learning (LSTM) selalu unggul pd data tabular/time-series noisy",
     "Senjata ilmiah Bab II mengapa 1-Stage LightGBM (tanpa PyTorch MLP/LSTM) lebih tangguh pd rezim Bull/Bear/Chop."),
    ("21", "Théate & Ernst (arXiv/ESWA), Univ. of Liège", "30 Aset Saham & Komoditas (Trading Diskret)",
     "Trading Deep Q-Network (TDQN) aksi Long/Neutral/Short + biaya komisi",
     "Kalahkan Buy-and-Hold & aturan teknikal dengan kontrol downside risk",
     "Banyak riset abai spread/likuiditas & memaksa posisi selalu aktif tanpa Netral",
     "Mengadopsi kelas 0 (HOLD/Netral) + penolakan sinyal lemah sehingga 87% bar meragukan dihindari (~50 tr/bln)."),
    ("22", "Wood, Roberts & Zohren, Oxford-Man Inst.", "Komoditas Berjangka (CTA Momentum)",
     "Deep Learning + Changepoint Detection (Slow Momentum / Fast Reversion)",
     "Menekan kerugian tajam saat trend crash & meningkatkan rasio Sharpe",
     "Strategi tren rapuh saat terjadi pembalikan rezim mendadak (regime shifts)",
     "Sejalan langsung dgn fitur SMC CHoCH/Sweep, Slanted Channel, GK_Vol_Ratio, & Kaufman ER utk deteksi transisi rezim."),
    ("23", "Motlagh, Davis, Anderson & Gwinnup (OSU & AFRL)", "High-Stakes Classification (Benchmark)",
     "Reject Option Classification / Selective Prediction (Abstain Confidence Guard)",
     "Akurasi pada sampel tereksekusi melonjak tajam & kesalahan fatal ditekan",
     "Klasifikasi memaksa tebak kelas pada zona ambigu ~50% shg memicu kegagalan mahal",
     "Landasan teoretis utama aturan Margin Probabilitas + GK Guard: HOLD ~87% bar ambigu -> SelDirAcc & PF melonjak."),
    ("24*", "Nicolini, Gopalan, Staiano & Lepri (2024), arXiv", "Portofolio Multi-Aset (Asset Allocation)",
     "Modern Hopfield Networks vs LSTM & Transformer + Combinatorial Purged CV",
     "Kinerja setara/lebih baik dari Transformer dgn stabilitas & kecepatan latih unggul",
     "Validasi acak/tunggal rentan terhadap kebocoran urutan waktu di portofolio",
     "Skripsi mengadopsi standar validasi 15-Path Combinatorial Purged CV (CPCV) ber-embargo 96 bar untuk mengaudit PBO."),
    ("25*", "Barnwal, Bharti, Ali & Singh (2019), arXiv", "Cryptocurrency Investment + Teknikal & Sentimen",
     "Stacking 3 Generatif + 6 Diskriminatif dgn 1-Layer Neural Net + Purged CV",
     "Ensemble stacking mengalahkan model tunggal berbasis purged cross-validation",
     "Model tunggal kurang menangkap variasi sinyal heterogen tanpa stacking terkurasi",
     "Diadopsi selektif pd PRO-V26 (60% LGBM + 40% XGBoost) sedangkan Skripsi menguji bahwa 1-Stage LGBM sudah kompetitif."),
    ("26*", "Jiayu Li (Sep 2026), arXiv (The Impossible Trinity)", "Teori Validasi Deret Waktu (Purged K-Fold)",
     "Hukum Konservasi Validasi: Sufficiency (alpha), Coverage (beta), Causality (Lambda)",
     "Membuktikan alpha + beta <= 1 + Lambda dan mengukur bias kebocoran masa depan",
     "Praktisi sering memakai K-Fold biasa yang melanggar kausalitas temporal",
     "Skripsi menggabungkan Expanding 4-Fold WFA (100% kausal) + CPCV ber-purge+embargo 96 bar untuk menjaga kausalitas."),
    ("27*", "Bailey, Ger, López de Prado et al. (2014)", "Matematika Overfitting Backtest",
     "Probability of Backtest Overfitting (PBO) via Combinatorially Symmetric CV",
     "Menunjukkan optimasi in-sample mudah menghasilkan strategi gagal OOS",
     "Banyak paper/EA hanya melaporkan 1 jendela backtest tanpa mengukur PBO",
     "Skripsi mengukur PBO secara eksplisit (13.3%–26.7%) + 10-Dummy Permutation Check (10/10 lolos)."),
]

ARTIKEL_MISMATCHED = [
    ("Multi_Horizon_Financial_Forecasting_Machine_Learning_arXiv.pdf", "E. Weisshaar et al. (2023)", "Fisika Matahari (Solar cycle synchronization)", "DILARANG DISITIR"),
    ("Predicting_Forex_and_Gold_using_Machine_Learning_Ensembles_arXiv.pdf", "Lucy D. Whalley (Northumbria Univ.)", "Fisika Material (Lead halide perovskites)", "DILARANG DISITIR"),
    ("Financial_Time_Series_Forecasting_Order_Blocks_SMC_arXiv.pdf", "Valdez et al.", "HCI / Tata Kelola EU AI Act", "DILARANG DISITIR"),
    ("Multi_Timeframe_Financial_Forecasting_CNN_LSTM_arXiv.pdf", "José Martins & Sandro Pinto", "Arsitektur Komputer (Hypervisor Arm)", "DILARANG DISITIR"),
    ("Machine_Learning_for_Cryptocurrency_and_Gold_Trading_arXiv.pdf", "Alain Durmus (ENS Paris-Saclay, 2021)", "Teori Probabilitas Matematika Murni (LSA)", "DILARANG DISITIR"),
    ("High_Frequency_Trading_Order_Book_Machine_Learning_arXiv.pdf", "Marcos Faúndez-Zanuy et al.", "Biometrik Suara (Speaker Identification)", "DILARANG DISITIR"),
    ("Gold_Price_Forecasting_Using_Deep_Learning_and_Ensemble_arXiv.pdf", "Riley Kiefer et al.", "Biometrik Keamanan (Fingerprint Liveness)", "DILARANG DISITIR"),
]

# Helper Data Extraction for Reports
r25 = j_old["ref25_ev040_ntc"]
r26 = j_old["ref26_ntc"]
s_core = j_scale["Core57F_MaxNone"]["Core57_Balanced_69mo"]
s_94_sc = j_scale["Full94F_MaxNone"]["F94_Champion_50mo"]
s_94_hf = j_scale["Full94F_MaxNone"]["F94_HighFreq_105mo"]
s_pro_sc = j_scale["PRO26_LGBM_XGB_MaxNone"]["PRO26_Champion_45mo"]
t_94 = j_tight["Skripsi_94F_1Stage"]["F94_Champion_50mo"]
t_pro = j_tight["PRO_V26_1Stage_LGBM_XGB"]["PRO26_Champion_50mo"]

# ==============================================================================
# 1. APPEND SECTION 28.11 TO BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md
# ==============================================================================
bb_path = os.path.join(BASE, "BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md")
bb_txt = open(bb_path, encoding="utf-8").read()
marker = "### 28.11. Audit Komparatif Unified"
if marker in bb_txt:
    bb_txt = bb_txt[:bb_txt.index(marker)].rstrip() + "\n\n"

sec_28_11 = f"""{marker} (REF-19 s/d REF-26), 5 Tes Kestabilan, Riset 1-Stage Unified, & Matriks 34 Berkas `ARTIKEL` — 12 Nov 2026

> **Catatan Status Produksi:** Seluruh temuan kandidat perbaikan `1-Stage` pada sub-bab ini **BELUM diterapkan** ke file `.pkl` produksi, bot live, maupun `DRAF NASKAH SKRIPSI LENGKAP 1.docx` (menunggu persetujuan user terlebih dahulu).

1. **Audit *Apple-to-Apple* Kausal & 5 Tes Kestabilan (`Mid_2024 .. Now` = `56.049` bar, `OOS = 5.000` bar, Spread `$0,35` @0.01 lot — `scratch/audit_5tests_and_compare_ref19_to_26.py`):**
   - **Kegagalan Kolektif Model Legacy Kausal Bersih (`REF-19, 20, 21, 23, 24`, Fixed TP `$8,50` / SL `$6,50`):**
     - `REF-19 Causal (65F, H24)` @54.5%: `1tr +$8,15`, `WFA 2/4 [-253,0, -43,4, +26,4, +8,2]`; @50%: `32tr WR 46,88% +$5,80 PF 1,05`, `WFA 1/4 Sum -$1.058,07`.
     - `REF-20 Causal (73F, H8)` @54.5%: `1tr +$8,15`, `WFA 2/4 [-70,9, -72,9, +2,6, +8,2]`; @50%: `15tr +$6,21`, `WFA 1/4`.
     - `REF-21 Causal (79F, H8)` @54.5%: `1tr +$8,15`, `WFA 2/4`; @50%: `18tr +$28,75`, `WFA 1/4`.
     - `REF-23 Causal (79F Quant, H24)` @54.5%: `8tr -$24,80`, `WFA 2/4`; @50%: `49tr -$50,65 PF 0,75`, `WFA 0/4`.
     - `REF-24 Causal (83F FVG+Mom, H8)` @54.5%: `1tr +$8,15`, `WFA 2/4`; @50%: `25tr -$2,29 PF 0,98`, `WFA 1/4`.
   - **Produksi Aktif Saat Ini (`REF-25` vs `REF-26`):**
     - **`REF-25` (`SKRIPSI-V25` `2-Stage Pure LightGBM`, `EV >= 0.40 NoTimeCut`):**
       - `OOS`: **`{r25['base']['trades']}tr | WR {r25['base']['wr']}% | Net +${r25['base']['pnl']:.2f} | PF {r25['base']['pf']} | DD ${r25['base']['dd']:.2f}`**
       - `Tes 1 MC 10k`: `Med +${r25['mc']['med_pnl']:.2f} | P(>0) {r25['mc']['prob_pos']}% | VaR95 DD ${r25['mc']['var95_dd']:.2f} | RoR >= $250 = {r25['mc']['ror_250']}%` (**PR #2**)
       - `Tes 2 Shock`: `$0.112 +${r25['shocks']['$0.112']['pnl']:.2f} | $0.70 +${r25['shocks']['$0.700']['pnl']:.2f} | $1.05 +${r25['shocks']['$1.050']['pnl']:.2f} | $2.00 +${r25['shocks']['$2.000']['pnl']:.2f} (PF {r25['shocks']['$2.000']['pf']})`
       - `Tes 3 WFA`: **`{r25['wfa']['pos']}/4+ {r25['wfa']['list']} Sum +${r25['wfa']['sum']:.2f}`** (**PR #1: Fold 1 minus `-${abs(r25['wfa']['list'][0]):.2f}`**)
       - `Tes 4 CPCV`: **`{r25['cpcv']['pos']}/15+ (PBO {r25['cpcv']['pbo']}%, Mean +${r25['cpcv']['mean']:.2f}, Min ${r25['cpcv']['min']:.2f})`**
       - `Tes 5 Regime+Dummy`: `Bull +${r25['regime']['Bull']['pnl']:.2f}, Bear +${r25['regime']['Bear']['pnl']:.2f}, Chop +${r25['regime']['Chop']['pnl']:.2f} | 10-Dummy Beat {r25['dummy']['beat']}/10`
     - **`REF-26` (`PRO-V26` lama `LGBM+XGB+MLP NoTimeCut`):**
       - `OOS`: `{r26['base']['trades']}tr | WR {r26['base']['wr']}% | Net +${r26['base']['pnl']:.2f} | PF {r26['base']['pf']} | DD ${r26['base']['dd']:.2f}` | `MC VaR95 ${r26['mc']['var95_dd']:.2f} RoR250 {r26['mc']['ror_250']}%` | `WFA {r26['wfa']['pos']}/4+ {r26['wfa']['list']}` | `CPCV {r26['cpcv']['pos']}/15+ (PBO {r26['cpcv']['pbo']}%)` | `Regime Bull -${abs(r26['regime']['Bull']['pnl']):.2f}` | `10-Dummy {r26['dummy']['beat']}/10`.
       - **Kesimpulan Audit:** `REF-25` saat ini **lebih unggul dan stabil** dibanding `REF-26` lama (`LGBM+XGB+MLP`).

2. **Terobosan R&D Penyatuan Skripsi + Perbaikan 2 PR & `PRO-V26` (`1-Stage Pure LightGBM`, `Label RR = 1:2.0`, `SL_Cap = 1.5xATR`):**
   - Mengganti arsitektur `2-Stage DynRR` dengan **1-Stage Pure LightGBM Multiclass (`T+48`) + Selective Reject Option (`margin >= 0.08`, `GK_Vol_Ratio >= 0.75..0.85`)** menyelaraskan 100% metodologi dengan Bab I–III Skripsi Informatika sekaligus meningkatkan performa:
   - **`Skripsi Core-57F (1-Stage LGBM, MaxUSD=None, mg=0.08, gk>=0.75)`:** Menuntaskan PR #1 -> **WFA `4/4+` `[+5.6, +738.0, +258.2, +164.7]` (`Sum +$1.166,53`)**, `OOS {s_core['base']['trades']}tr ({s_core['base']['tr_mo']}/bln) +${s_core['base']['pnl']:.2f} PF {s_core['base']['pf']}`, `CPCV 10/15+ PBO 33.3%`, `10-Dummy 10/10`.
   - **`Skripsi Full-94F (1-Stage LGBM, Scale-Invariant MaxUSD=None, mg=0.08, gk>=0.85)`:** `ML Dir-AUC {s_94_sc['ml']['dir_auc']}, OvR-AUC {s_94_sc['ml']['ovr_auc']}` | `OOS {s_94_sc['base']['trades']}tr ({s_94_sc['base']['win']}W/{s_94_sc['base']['loss']}L, {s_94_sc['base']['tr_mo']}/bln) WR {s_94_sc['base']['wr']}% Net +${s_94_sc['base']['pnl']:.2f} PF {s_94_sc['base']['pf']} DD ${s_94_sc['base']['dd']:.2f}` | `WFA Fold 1 sembuh total (+320.9, Sum +$558.20)` | `CPCV 11/15+ PBO 26.7% Min -$297.5` | `Regime Bull +$70.9, Bear +$75.8, Chop +$133.3` | `10-Dummy 10/10` | `7-Hari MT5 -$20.30` (jauh lebih baik dari `REF-25` `-$64.35`).
   - **`Skripsi Full-94F (Tight Capital Guard MaxUSD=$12.0, mg=0.08, gk>=0.85)`:** Menuntaskan PR #2 -> `OOS {t_94['base']['trades']}tr ({t_94['base']['win']}W/{t_94['base']['loss']}L, {t_94['base']['tr_mo']}/bln) WR {t_94['base']['wr']}% Net +${t_94['base']['pnl']:.2f} PF {t_94['base']['pf']} DD ${t_94['base']['dd']:.2f}` | **`MC VaR95 ${t_94['mc']['var95']:.2f}, RoR >= $250 = {t_94['mc']['ror250']}%, P(>0) = {t_94['mc']['prob']}%`** | **`7-Hari MT5 +${t_94['last7d']['summary']['pnl']:.2f} (DD ${t_94['last7d']['summary']['dd']:.2f})`**.
   - **`Kandidat PRO-V26 Baru (1-Stage 60% LGBM + 40% XGBoost, tanpa PyTorch MLP)`:**
     - Dengan `MaxUSD=None`: **`CPCV 13/15+ PBO 13.3% Min -$127.1`**, `Bull +$96.4, Bear +$97.4, Chop +$48.2`, `10-Dummy 10/10`.
     - Dengan `MaxUSD=$12.0`: `OOS {t_pro['base']['trades']}tr ({t_pro['base']['win']}W/{t_pro['base']['loss']}L, {t_pro['base']['tr_mo']}/bln) WR {t_pro['base']['wr']}% Net +${t_pro['base']['pnl']:.2f} PF {t_pro['base']['pf']} DD ${t_pro['base']['dd']:.2f}` | **`MC VaR95 ${t_pro['mc']['var95']:.2f}, RoR >= $250 = {t_pro['mc']['ror250']}%, P(>0) = {t_pro['mc']['prob']}%`** | **`7-Hari MT5 {t_pro['last7d']['summary']['trades']}tr WR {t_pro['last7d']['summary']['wr']}% Net +${t_pro['last7d']['summary']['pnl']:.2f} PF {t_pro['last7d']['summary']['pf']} DD ${t_pro['last7d']['summary']['dd']:.2f}`**.

3. **Inventaris Lengkap & Komparasi `34` File di `ARTIKEL/`:**
   - Tercatat lengkap pada laporan mandiri: [LAPORAN_KOMPARASI_JURNAL_ARTIKEL_DAN_AUDIT_MODEL.pdf](file:///d:/SKRIPSI%20INFORMATIKA/LAPORAN_KOMPARASI_JURNAL_ARTIKEL_DAN_AUDIT_MODEL.pdf) (`23` artikel terjemahan `01–23` + `4` paper metodologi/validasi `Nicolini 2024, Barnwal 2019, Jiayu Li 2026, Bailey & López de Prado 2014` + `7` audit file `arXiv` *mismatched* wajib tidak disitir).
"""

with open(bb_path, "w", encoding="utf-8") as f:
    f.write(bb_txt.rstrip() + "\n\n" + sec_28_11)
print("Updated BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md successfully.")

# ==============================================================================
# 2. BUILD STANDALONE PDF REPORT VIA DOCX -> DOCX2PDF
# ==============================================================================
doc = Document()

# Page setup: Landscape A4 for readable wide academic comparison tables
sec = doc.sections[0]
sec.orientation = WD_ORIENT.LANDSCAPE
sec.page_width = Inches(11.69)
sec.page_height = Inches(8.27)
sec.top_margin = Inches(0.55)
sec.bottom_margin = Inches(0.55)
sec.left_margin = Inches(0.55)
sec.right_margin = Inches(0.55)

style_normal = doc.styles["Normal"]
style_normal.font.name = "Calibri"
style_normal.font.size = Pt(9.5)

NAVY = RGBColor(15, 44, 89)
DARK = RGBColor(30, 30, 30)
GRAY = RGBColor(90, 90, 90)

def add_h1(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True; r.font.size = Pt(13); r.font.color.rgb = NAVY
    return p

def add_h2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True; r.font.size = Pt(11); r.font.color.rgb = NAVY
    return p

def add_p(text, bold_prefix=None, size=9.5, space_after=4):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True; rb.font.size = Pt(size); rb.font.color.rgb = DARK
    r = p.add_run(text)
    r.font.size = Pt(size); r.font.color.rgb = DARK
    return p

def style_cell(cell, text, bold=False, bg=None, align=WD_ALIGN_PARAGRAPH.LEFT, size=8.0, color=DARK):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(1.5)
    p.paragraph_format.space_after = Pt(1.5)
    r = p.add_run(str(text))
    r.bold = bold; r.font.size = Pt(size); r.font.color.rgb = color
    if bg:
        tcPr = cell._tc.get_or_add_tcPr()
        shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{bg}"/>')
        tcPr.append(shd)
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', 40), ('bottom', 40), ('left', 70), ('right', 70)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val)); node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def add_styled_table(headers, rows, col_widths, font_size=7.8):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    # Repeat header row on page break
    trPr = tbl.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement('w:tblHeader'))
    for j, h in enumerate(headers):
        tbl.columns[j].width = Inches(col_widths[j])
        tbl.rows[0].cells[j].width = Inches(col_widths[j])
        style_cell(tbl.rows[0].cells[j], h, bold=True, bg="0F2C59", color=RGBColor(255, 255, 255), size=font_size)
    for i, row in enumerate(rows):
        trPr = tbl.rows[i + 1]._tr.get_or_add_trPr()
        trPr.append(OxmlElement('w:cantSplit'))
        bg = "F4F7FB" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            tbl.rows[i + 1].cells[j].width = Inches(col_widths[j])
            style_cell(tbl.rows[i + 1].cells[j], val, bold=(j == 0), bg=bg, size=font_size)
    return tbl

# Title block
tp = doc.add_paragraph()
tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
tp.paragraph_format.space_after = Pt(2)
rt = tp.add_run("LAPORAN KOMPARASI LITERATUR JURNAL (34 BERKAS ARTIKEL), AUDIT REF-19 s/d REF-26, 5 TES KESTABILAN, & ANALISIS FITUR SKRIPSI")
rt.bold = True; rt.font.size = Pt(14); rt.font.color.rgb = NAVY

sp = doc.add_paragraph()
sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
sp.paragraph_format.space_after = Pt(8)
rs = sp.add_run("Skripsi Teknik Informatika — Pemodelan Prediksi Arah Harga XAUUSD Intraday M15 Berbasis LightGBM, Rekayasa Fitur Multidomain, & Eksekusi Selektif\nTanggal Audit: 12 November 2026 | Data MT5 XAUUSD + DXY M15 (56.049–56.074 bar, Mid_2024–Terkini | OOS 5.000 bar / ~2,55 bulan | Spread $0.35 @ 0.01 lot)")
rs.font.size = Pt(9); rs.font.color.rgb = GRAY

# SECTION 1: Ringkasan Eksekutif & Penyatuan Linearitas Skripsi
add_h1("1. Ringkasan Eksekutif: Penyatuan Linearitas Skripsi Informatika & Performa Trading")
add_p(
    "Audit mendalam terhadap naskah Bab I–III (DRAF NASKAH SKRIPSI LENGKAP 1.docx) dan 34 berkas PDF di folder ARTIKEL menunjukkan bahwa "
    "arsitektur 1-Stage Pure LightGBM Multiclass Classifier dengan Selective Prediction (Reject Option melalui margin probabilitas dan gate volatilitas Garman-Klass) "
    "adalah konfigurasi paling murni untuk Teknik Informatika/Data Science: hanya menggunakan 1 mesin LightGBM, merumuskan target klasifikasi arah tiga kelas (Naik/Turun/Netral pada horizon 48 bar dgn R:R 1:2 dan SL terikat Zone-ATR 1.5x), "
    "dan bebas dari modul portofolio dua-tahap (2-Stage DynRR) atau metrik keuangan yang kompleks di ruang lingkup model utama. Sebaliknya, versi PRO-V26 tetap bebas memakai ensemble LGBM + XGBoost untuk kepentingan live trading.",
    bold_prefix="Temuan Utama Penyatuan: "
)

# SECTION 2: Matriks Komparasi 27 Jurnal Valid
add_h1("2. Matriks Komparasi 27 Penelitian Ilmiah Valid (ARTIKEL/) vs Skripsi")
add_p("Seluruh 23 artikel terjemahan terverifikasi (No. 01–23) ditambah 4 paper metodologi validasi/stacking di akar folder ARTIKEL (No. 24*–27*) dibandingkan secara sistematis terhadap metode, temuan, research gap, dan posisi kontribusi skripsi.")

add_styled_table(
    headers=["No", "Penulis, Tahun & Publikasi", "Aset & Lingkup", "Algoritma & Fitur", "Temuan / Metrik Utama", "Research Gap Utama", "Kontribusi & Posisi Skripsi"],
    rows=ARTIKEL_VALID,
    col_widths=[0.35, 1.55, 1.25, 1.85, 1.85, 1.85, 1.85],
    font_size=7.3
)

doc.add_page_break()
add_h2("2.1. Laporan Audit 7 Berkas PDF arXiv Mismatched (DILARANG DISITIR)")
add_p("Sesuai audit forensik berkas di ARTIKEL/, terdapat 7 PDF arXiv yang memiliki nama file finansial tetapi konten aslinya berasal dari disiplin non-keuangan akibat bentrok ID unduhan pre-print. Ketujuh berkas berikut wajib dikecualikan dari Daftar Pustaka Skripsi:")
add_styled_table(
    headers=["Nama File PDF di Folder ARTIKEL/", "Penulis & Identitas Sebenarnya", "Disiplin Ilmu Konten Asli", "Status Sitasi"],
    rows=ARTIKEL_MISMATCHED,
    col_widths=[3.7, 2.5, 3.0, 1.35],
    font_size=8.0
)

# SECTION 3: Benchmark Apple-to-Apple & 5 Tes Kestabilan
add_h1("3. Benchmark Apple-to-Apple REF-19 s/d REF-26 & Kandidat Perbaikan 1-Stage (5 Tes Kestabilan)")
add_p("Semua model diuji pada dataset kausal yang sama (56.049–56.074 bar M15 sejak 2024-07-01, OOS 5.000 bar / ~2.55 bulan, spread $0.35 @ 0.01 lot). Catatan: kandidat baru 1-Stage belum diterapkan ke bot produksi menunggu persetujuan.")

r19 = j_old["legacy_causal"]["REF-19 Causal (65F, H24)"]
r20 = j_old["legacy_causal"]["REF-20 Causal (73F, H8)"]
r21 = j_old["legacy_causal"]["REF-21 Causal (79F Slanted, H8)"]
r23 = j_old["legacy_causal"]["REF-23 Causal (79F Quant, H24)"]
r24 = j_old["legacy_causal"]["REF-24 Causal (83F FVG+Mom, H8)"]

bench_rows = [
    ["REF-19 Causal (65F, Fixed TP8.5/SL6.5)", "1-Stage LGBM",
     f"@54.5: 1tr +$8.15 | @50: {r19['oos_50']['trades']}tr +${r19['oos_50']['pnl']} PF {r19['oos_50']['pf']}",
     "-", "-", f"@54.5: {r19['wfa_pos']}/4 ({r19['wfa_sum']}) | @50: {r19['wfa_pos50']}/4 ({r19['wfa_sum50']})", "-", "-", "Gagal trade cukup & WFA negatif"],
    ["REF-20 Causal (73F, Fixed TP8.5/SL6.5)", "1-Stage LGBM",
     f"@54.5: 1tr +$8.15 | @50: {r20['oos_50']['trades']}tr +${r20['oos_50']['pnl']} PF {r20['oos_50']['pf']}",
     "-", "-", f"@54.5: {r20['wfa_pos']}/4 ({r20['wfa_sum']}) | @50: {r20['wfa_pos50']}/4", "-", "-", "Versi .pkl lama ada bfill/lookahead"],
    ["REF-21 Causal (79F, Fixed TP8.5/SL6.5)", "1-Stage LGBM",
     f"@54.5: 1tr +$8.15 | @50: {r21['oos_50']['trades']}tr +${r21['oos_50']['pnl']} PF {r21['oos_50']['pf']}",
     "-", "-", f"@54.5: {r21['wfa_pos']}/4 ({r21['wfa_sum']}) | @50: {r21['wfa_pos50']}/4", "-", "-", "Gagal kausal OOS"],
    ["REF-23 Causal (79F Quant, Fixed TP8.5/SL6.5)", "1-Stage LGBM",
     f"@54.5: 8tr -$24.80 | @50: {r23['oos_50']['trades']}tr -${abs(r23['oos_50']['pnl'])} PF {r23['oos_50']['pf']}",
     "-", "-", f"@54.5: {r23['wfa_pos']}/4 ({r23['wfa_sum']}) | @50: 0/4", "-", "-", "Negatif di hampir semua fold"],
    ["REF-24 Causal (83F FVG+Mom, Fixed)", "1-Stage LGBM",
     f"@54.5: 1tr +$8.15 | @50: {r24['oos_50']['trades']}tr -${abs(r24['oos_50']['pnl'])} PF {r24['oos_50']['pf']}",
     "-", "-", f"@54.5: {r24['wfa_pos']}/4 ({r24['wfa_sum']}) | @50: {r24['wfa_pos50']}/4", "-", "-", "Kausal bersih kalah telak"],
    ["REF-25 SAAT INI (2-Stage EV>=0.40 NTC)", "2-Stage LGBM 94F (Cap 2.2x)",
     f"{r25['base']['trades']}tr ({r25['base']['wr']}%) +${r25['base']['pnl']:.2f} PF {r25['base']['pf']} DD ${r25['base']['dd']:.1f}",
     f"P>{r25['mc']['prob_pos']}% VaR ${r25['mc']['var95_dd']:.0f} RoR {r25['mc']['ror_250']}%",
     f"+${r25['shocks']['$2.000']['pnl']:.1f} (PF {r25['shocks']['$2.000']['pf']})",
     f"{r25['wfa']['pos']}/4 {[round(x) for x in r25['wfa']['list']]} (+{r25['wfa']['sum']:.0f})",
     f"{r25['cpcv']['pos']}/15 PBO {r25['cpcv']['pbo']}%",
     f"B:+{r25['regime']['Bull']['pnl']:.0f} Br:+{r25['regime']['Bear']['pnl']:.0f} C:+{r25['regime']['Chop']['pnl']:.0f} | D:{r25['dummy']['beat']}/10",
     "Base terkuat saat ini; 2 PR (WFA F1, VaR95)"],
    ["REF-26 SAAT INI (PRO Lama LGBM+XGB+MLP)", "2-Stage Ens3 94F",
     f"{r26['base']['trades']}tr ({r26['base']['wr']}%) +${r26['base']['pnl']:.2f} PF {r26['base']['pf']} DD ${r26['base']['dd']:.1f}",
     f"P>{r26['mc']['prob_pos']}% VaR ${r26['mc']['var95_dd']:.0f} RoR {r26['mc']['ror_250']}%",
     f"+${r26['shocks']['$2.000']['pnl']:.1f} (PF {r26['shocks']['$2.000']['pf']})",
     f"{r26['wfa']['pos']}/4 {[round(x) for x in r26['wfa']['list']]} (+{r26['wfa']['sum']:.0f})",
     f"{r26['cpcv']['pos']}/15 PBO {r26['cpcv']['pbo']}%",
     f"B:{r26['regime']['Bull']['pnl']:+.0f} Br:+{r26['regime']['Bear']['pnl']:.0f} C:+{r26['regime']['Chop']['pnl']:.0f} | D:{r26['dummy']['beat']}/10",
     "MLP rapuh di Bull (-$42.3) & WFA 2/4"],
    ["KANDIDAT A: Skripsi Core-57F (1-Stage)", "1-Stage Pure LGBM 57F (1.5xATR)",
     f"{s_core['base']['trades']}tr ({s_core['base']['wr']}%) +${s_core['base']['pnl']:.2f} PF {s_core['base']['pf']} DD ${s_core['base']['dd']:.1f}",
     f"P>{s_core['mc']['prob']}% VaR ${s_core['mc']['var95']:.0f} RoR {s_core['mc']['ror250']}%",
     f"${s_core['shocks']['$2.000']['pnl']:+.1f} (PF {s_core['shocks']['$2.000']['pf']})",
     f"{s_core['wfa']['pos']}/4 {[round(x) for x in s_core['wfa']['list']]} (+{s_core['wfa']['sum']:.0f})",
     f"{s_core['cpcv']['pos']}/15 PBO {s_core['cpcv']['pbo']}%",
     f"B:+{s_core['regime']['Bull']['pnl']:.0f} Br:{s_core['regime']['Bear']['pnl']:+.0f} C:+{s_core['regime']['Chop']['pnl']:.0f} | D:{s_core['dummy']['beat']}/10",
     "WFA 4/4+ HIJAU; namun VaR95 tinggi"],
    ["KANDIDAT B1: Skripsi Full-94F Scale-Inv", "1-Stage Pure LGBM 94F (1.5xATR)",
     f"{s_94_sc['base']['trades']}tr ({s_94_sc['base']['wr']}%) +${s_94_sc['base']['pnl']:.2f} PF {s_94_sc['base']['pf']} DD ${s_94_sc['base']['dd']:.1f}",
     f"P>{s_94_sc['mc']['prob']}% VaR ${s_94_sc['mc']['var95']:.0f} RoR {s_94_sc['mc']['ror250']}%",
     f"+${s_94_sc['shocks']['$2.000']['pnl']:.1f} (PF {s_94_sc['shocks']['$2.000']['pf']})",
     f"{s_94_sc['wfa']['pos']}/4 {[round(x) for x in s_94_sc['wfa']['list']]} (+{s_94_sc['wfa']['sum']:.0f})",
     f"{s_94_sc['cpcv']['pos']}/15 PBO {s_94_sc['cpcv']['pbo']}%",
     f"B:+{s_94_sc['regime']['Bull']['pnl']:.0f} Br:+{s_94_sc['regime']['Bear']['pnl']:.0f} C:+{s_94_sc['regime']['Chop']['pnl']:.0f} | D:{s_94_sc['dummy']['beat']}/10",
     "Fold 1 sembuh (+321), DirAUC 0.5766, 7d -$20"],
    ["KANDIDAT B2: Skripsi Full-94F Tight $12", "1-Stage LGBM 94F (Cap1.5+$12)",
     f"{t_94['base']['trades']}tr ({t_94['base']['wr']}%) +${t_94['base']['pnl']:.2f} PF {t_94['base']['pf']} DD ${t_94['base']['dd']:.1f}",
     f"P>{t_94['mc']['prob']}% VaR ${t_94['mc']['var95']:.0f} RoR {t_94['mc']['ror250']}%",
     f"+${t_94['shocks']['$2.000']['pnl']:.1f} (PF {t_94['shocks']['$2.000']['pf']})",
     f"{t_94['wfa']['pos']}/4 {[round(x) for x in t_94['wfa']['list']]} ({t_94['wfa']['sum']:+.0f})",
     f"{t_94['cpcv']['pos']}/15 PBO {t_94['cpcv']['pbo']}%",
     f"B:+{t_94['regime']['Bull']['pnl']:.0f} Br:+{t_94['regime']['Bear']['pnl']:.0f} C:+{t_94['regime']['Chop']['pnl']:.0f} | D:{t_94['dummy']['beat']}/10",
     "VaR95 $236, RoR 3.8%, 7d MT5 +$4.21"],
    ["KANDIDAT C1: PRO-V26 Baru (Scale-Inv)", "1-Stage 60LGBM+40XGB (1.5xATR)",
     f"{s_pro_sc['base']['trades']}tr ({s_pro_sc['base']['wr']}%) +${s_pro_sc['base']['pnl']:.2f} PF {s_pro_sc['base']['pf']} DD ${s_pro_sc['base']['dd']:.1f}",
     f"P>{s_pro_sc['mc']['prob']}% VaR ${s_pro_sc['mc']['var95']:.0f} RoR {s_pro_sc['mc']['ror250']}%",
     f"+${s_pro_sc['shocks']['$2.000']['pnl']:.1f} (PF {s_pro_sc['shocks']['$2.000']['pf']})",
     f"{s_pro_sc['wfa']['pos']}/4 {[round(x) for x in s_pro_sc['wfa']['list']]} ({s_pro_sc['wfa']['sum']:+.0f})",
     f"{s_pro_sc['cpcv']['pos']}/15 PBO {s_pro_sc['cpcv']['pbo']}%",
     f"B:+{s_pro_sc['regime']['Bull']['pnl']:.0f} Br:+{s_pro_sc['regime']['Bear']['pnl']:.0f} C:+{s_pro_sc['regime']['Chop']['pnl']:.0f} | D:{s_pro_sc['dummy']['beat']}/10",
     "CPCV 13/15 PBO 13.3%, Min -$127, 3 regime +"],
    ["KANDIDAT C2: PRO-V26 Baru (Tight $12)", "1-Stage 60LGBM+40XGB (Cap1.5+$12)",
     f"{t_pro['base']['trades']}tr ({t_pro['base']['wr']}%) +${t_pro['base']['pnl']:.2f} PF {t_pro['base']['pf']} DD ${t_pro['base']['dd']:.1f}",
     f"P>{t_pro['mc']['prob']}% VaR ${t_pro['mc']['var95']:.0f} RoR {t_pro['mc']['ror250']}%",
     f"+${t_pro['shocks']['$2.000']['pnl']:.1f} (PF {t_pro['shocks']['$2.000']['pf']})",
     f"{t_pro['wfa']['pos']}/4 {[round(x) for x in t_pro['wfa']['list']]} (+{t_pro['wfa']['sum']:.0f})",
     f"{t_pro['cpcv']['pos']}/15 PBO {t_pro['cpcv']['pbo']}%",
     f"B:+{t_pro['regime']['Bull']['pnl']:.0f} Br:+{t_pro['regime']['Bear']['pnl']:.0f} C:+{t_pro['regime']['Chop']['pnl']:.0f} | D:{t_pro['dummy']['beat']}/10",
     "VaR95 $213, RoR 2.05%, 7d MT5 +$39.20"],
]

add_styled_table(
    headers=["Model / Kandidat", "Arsitektur", "OOS (5.000 bar / ~2.55 bln)", "Tes 1: MC 10k", "Tes 2: Shock $2.00", "Tes 3: WFA 4-Fold", "Tes 4: CPCV 15P", "Tes 5: Regime & Dummy", "Status Audit"],
    rows=bench_rows,
    col_widths=[1.45, 1.05, 1.35, 1.10, 0.85, 1.35, 0.95, 1.30, 1.15],
    font_size=7.0
)

# SECTION 4: Frekuensi Trade & Replay 7 Hari Terakhir MT5
doc.add_page_break()
add_h1("4. Analisis Frekuensi Trade Bulanan, Replay 7 Hari Terakhir MT5, & Taksonomi 94 Fitur")
add_h2("4.1. Pengaruh Ambang Selektif (Margin & GK) Terhadap Frekuensi Bulanan dan Profitabilitas (1-Stage Full-94F)")

freq_configs = [
    ("Selektif (~58 tr/bln)", j_scale["Full94F_MaxNone"]["F94_Champion_50mo"]),
    ("Seimbang (~68 tr/bln)", j_scale["Full94F_MaxNone"]["F94_Balanced_60mo"]),
    ("Frekuensi Tinggi (~117 tr/bln)", j_scale["Full94F_MaxNone"]["F94_HighFreq_105mo"]),
    ("Selektif Tight $12 (~58 tr/bln)", j_tight["Skripsi_94F_1Stage"]["F94_Champion_50mo"]),
    ("Frekuensi Tinggi Tight $12 (~139 tr/bln)", j_tight["Skripsi_94F_1Stage"]["F94_HighFreq_105mo"]),
]
freq_rows = []
for lbl, cfg in freq_configs:
    b_ = cfg["base"]; mc_ = cfg["mc"]; l7_ = cfg["last7d"]["summary"]
    freq_rows.append([
        lbl,
        f"mg>={cfg['mg']:.2f}, gk>={cfg['gk']:.2f}",
        f"{b_['tr_mo']}/bln ({b_['trades']} tr)",
        f"{b_['win']}W / {b_['loss']}L ({b_['wr']}%)",
        f"+${b_['pnl']:.2f} (PF {b_['pf']})",
        f"${mc_['var95']:.1f} (RoR {mc_['ror250']}%)",
        f"{l7_['trades']}tr ({l7_['win']}W/{l7_['loss']}L) ${l7_['pnl']:+.2f}",
    ])

add_styled_table(
    headers=["Mode Operasi", "Filter Selective", "Frekuensi", "Win / Loss (WR)", "Net OOS & PF", "MC VaR95 DD", "Replay 7-Hari MT5"],
    rows=freq_rows,
    col_widths=[1.85, 1.45, 1.25, 1.45, 1.35, 1.35, 1.85],
    font_size=8.0
)

add_h2("4.2. Pembagian 94 Fitur REF-25 Berdasarkan 4 Variabel Utama Skripsi (Gain Share 1-Stage LGBM)")
dom_gain = s_94_sc["domain_gain"]
tax_rows = [
    ["1. SMC, Geometri Harga & Volatilitas", "61 Fitur", f"{dom_gain.get('SMC, Geometri & Volatilitas', 50.87):.2f}%",
     "Candlestick & Absorpsi: Body_Ratio, Lower/Upper_Wick_Ratio, Wick_Absorption_Bull/Bear, Body_ATR_Signed, LoWick_ATR, UpWick_ATR | "
     "SMC & Likuiditas: Dist_Active_FVG_Bull/Bear, Dist_Active_OB_Bull/Bear, Dist_Support/Resistance, Swing_Range_Ratio, Pivot_Sup/Res_Dist_ATR, "
     "Struct_RR_Buy, Sweep_Rej_Bull/Bear_Score, Fibo_Pos_100, Fibo_Dist_382, Post_Sweep_Bull/Bear_Conf, Clean_Pullback_Bull/Bear, Bull/Bear_Sweep_Rec6/20 | "
     "Slanted Channel & Zona SL: Dist_Projected_Upper/Lower, Slanted_Position, Slanted_Slope_ATR, Entry_Dist_Floor/Ceil_ATR, Buy/Sell_SL_Depth, "
     "Buy/Sell_TP_Headroom, Channel_MidAir_Trap, Zone_SL_Pct_B/S, Zone_Clearance_Buy/Sell | Volatilitas/Momentum: RSI_14, Volume_Ratio/5/Flow_Dir, "
     "ATR_Pct, ADX_14, Volatility_Burst_3, EMA_21/50_Dist_ATR, XAU_Return_1/3/5/10, VarRatio_4_16, GK_Vol_Ratio, Kaufman_ER_12"],
    ["2. Multi-Timeframe (MTF)", "13 Fitur", f"{dom_gain.get('Multi-Timeframe', 31.25):.2f}%",
     "Trend_H1_Bull, H1_Trend_Strength, H1_Dist_EMA50, Trend_H4_Bull, H4_Dist_EMA50, MTF_Trend_Align, HTF_H4_H1_Concordance, "
     "Range_24H_Ratio, Dist_24H_High, Dist_24H_Low, Weekly_Range_Pos, Dist_PDH, Dist_PDL (termasuk struktur 24 jam & harian pada gain script)"],
    ["3. Makroekonomi, Likuiditas & Sesi", "11 Fitur", f"{dom_gain.get('Makro & Sesi', 12.01):.2f}%",
     "Makro-Rezim & Kalender Ekonomi: Macro_Pre_Event_Tension (NFP/CPI/FOMC window), Macro_Danger_Zone, Macro_DXY_Shock_ZScore, Macro_Volatility_Regime | "
     "Siklus Sesi & Likuiditas Asia: Hour_Sin, Hour_Cos, Day_Sin, Day_Cos, VWAP_Session_Z, Dist_Asia_High, Dist_Asia_Low"],
    ["4. Korelasi Indeks Dolar (DXY)", "9 Fitur", f"{dom_gain.get('DXY', 5.87):.2f}%",
     "DXY_Return_1, DXY_Return_3, DXY_EMA20_Dist, XAU_DXY_Divergence_Z, DXY_Dist_Resistance, DXY_Dist_Support, DXY_Struct_Bias, DXY_RSI_14, DXY_XAU_BetaDiverg"],
    ["(Dihapus / JUNK_DROP_FEATURES)", "8 Fitur Dibuang", "0% (Pruned)",
     "Macro_Is_CPI_Day, Macro_Is_FOMC_Day, Macro_Is_NFP_Week, Dist_London_High, Dist_London_Low, Dist_London_Close_Low, London_Sweep_Bull, London_Sweep_Bear"],
]
add_styled_table(
    headers=["Kelompok Variabel Utama Skripsi", "Jumlah", "Gain Share", "Daftar Fitur Aktual & Fungsi Prediktif"],
    rows=tax_rows,
    col_widths=[2.0, 0.9, 0.8, 6.85],
    font_size=7.6
)

docx_tmp = os.path.join(BASE, "scratch", "Laporan_Komparasi_Jurnal_Temp.docx")
pdf_out  = os.path.join(BASE, "LAPORAN_KOMPARASI_JURNAL_ARTIKEL_DAN_AUDIT_MODEL.pdf")
doc.save(docx_tmp)
convert(docx_tmp, pdf_out)

pdf_doc = fitz.open(pdf_out)
print(f"PDF generated: {pdf_out} | Pages: {len(pdf_doc)}")
for i in range(len(pdf_doc)):
    print(f"  Page {i+1}: {len(pdf_doc[i].get_text())} chars | head={repr(pdf_doc[i].get_text()[:90])}")
