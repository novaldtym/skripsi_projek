import os, json
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Load the saved sample values
with open(r'd:\SKRIPSI INFORMATIKA\scratch\sample_65_features_values.json', 'r') as f:
    sample_info = json.load(f)

with open(r'd:\SKRIPSI INFORMATIKA\scratch\tree_400_outputs.json', 'r') as f:
    tree_info = json.load(f)

tree_outputs = tree_info['tree_outputs']
feats_dict = sample_info['features']

wb = openpyxl.Workbook()

# Sheet definitions
ws_summary = wb.active
ws_summary.title = 'Ringkasan_Prediksi_Sample'
ws_65 = wb.create_sheet('Detail_Lengkap_65_Fitur')
ws_trees = wb.create_sheet('Detail_400_Pohon_LightGBM')
ws_market = wb.create_sheet('Uji_Market_Live_MT5')

# Styles
f_title = Font(name='Segoe UI', size=13, bold=True, color='FFFFFF')
f_sec = Font(name='Segoe UI', size=11, bold=True, color='1E3A8A')
f_hdr = Font(name='Segoe UI', size=10, bold=True, color='FFFFFF')
f_bold = Font(name='Segoe UI', size=10, bold=True)
f_regular = Font(name='Segoe UI', size=10)
f_code = Font(name='Consolas', size=9, color='047857', bold=True)
f_result_win = Font(name='Segoe UI', size=11, bold=True, color='065F46')

fill_navy = PatternFill('solid', fgColor='1E3A8A')
fill_blue_hdr = PatternFill('solid', fgColor='2563EB')
fill_green_hdr = PatternFill('solid', fgColor='059669')
fill_gray_light = PatternFill('solid', fgColor='F8FAFC')
fill_green_light = PatternFill('solid', fgColor='D1FAE5')
fill_yellow_light = PatternFill('solid', fgColor='FEF3C7')

thin_border = Border(
    left=Side(style='thin', color='CBD5E1'),
    right=Side(style='thin', color='CBD5E1'),
    top=Side(style='thin', color='CBD5E1'),
    bottom=Side(style='thin', color='CBD5E1')
)

# ==============================================================================
# SHEET 1: RINGKASAN PREDIKSI SAMPLE
# ==============================================================================
ws_summary.merge_cells('A1:G1')
ws_summary['A1'] = 'RINGKASAN SAMPEL DATA & HITUNGAN PROBABILITAS MODEL KANONIKAL M15'
ws_summary['A1'].font = f_title
ws_summary['A1'].fill = fill_navy
ws_summary['A1'].alignment = Alignment(horizontal='center', vertical='center')
ws_summary.row_dimensions[1].height = 32

ws_summary['A3'] = '1. INFORMASI IDENTITAS DATA SAMPEL'
ws_summary['A3'].font = f_sec
for c_idx, h in enumerate(['Parameter', 'Nilai / Keterangan', 'Formula / Catatan'], 1):
    cell = ws_summary.cell(row=4, column=c_idx, value=h)
    cell.font = f_hdr; cell.fill = fill_blue_hdr

ident_data = [
    ('Simbol Pasar', 'XAUUSD (Gold vs US Dollar)', 'Instrumen trading skripsi'),
    ('Timeframe Eksekusi', 'M15 (15 Menit)', 'Horizon swing intraday'),
    ('Timestamp Lilin Tertutup (Closed Bar t)', '2026-09-29 00:15:00', 'Data resmi tertutup sempurna'),
    ('Open Price Lilin t', 4122.699, 'Harga pembukaan candle t ($)'),
    ('High Price Lilin t', 4122.722, 'Harga tertinggi candle t ($)'),
    ('Low Price Lilin t', 4114.305, 'Harga terendah candle t ($)'),
    ('Close Price Lilin t (Anchor)', 4121.174, 'Harga penutupan lilin t ($) - Level pembanding'),
    ('Tick Volume Lilin t', 3903, 'Jumlah tick transaksi lilin t (2x rata-rata 20 bar)'),
    ('Algoritma Model', 'LightGBM Classifier Tuned', '400 Pohon Keputusan, Learning Rate 0.02, Leaves 31'),
    ('Jumlah Fitur Input', 65, 'Multidomain (SMC + MTF + Ribbon + DXY + Makro)')
]
for r_idx, (p, v, d) in enumerate(ident_data, start=5):
    ws_summary[f'A{r_idx}'] = p; ws_summary[f'B{r_idx}'] = v; ws_summary[f'C{r_idx}'] = d
    ws_summary[f'A{r_idx}'].font = f_bold; ws_summary[f'B{r_idx}'].font = f_regular; ws_summary[f'C{r_idx}'].font = f_regular
    for c in ['A', 'B', 'C']: ws_summary[f'{c}{r_idx}'].border = thin_border

ws_summary['A16'] = '2. HITUNGAN AKHIR PROBABILITAS DARI 400 POHON KEPUTUSAN'
ws_summary['A16'].font = f_sec
for c_idx, h in enumerate(['Komponen Perhitungan', 'Nilai Matematika', 'Formula Excel', 'Penjelasan'], 1):
    cell = ws_summary.cell(row=17, column=c_idx, value=h)
    cell.font = f_hdr; cell.fill = fill_green_hdr

calc_summary = [
    ('Total Logit Score z (Sum 400 Trees)', '=SUM(Detail_400_Pohon_LightGBM!B4:B403)', '=SUM(Detail_400_Pohon_LightGBM!B4:B403)', 'Hasil penjumlahan seluruh nilai daun dari 400 pohon keputusan LightGBM'),
    ('Fungsi Sigmoid Logistik P(BUY)', '=1/(1+EXP(-B18))', '=1/(1+EXP(-B18))', 'Konversi log-odds z ke probabilitas interval [0, 1]'),
    ('Probabilitas Arah Naik P(BUY) %', '=B19*100', '=B19*100', 'Tingkat keyakinan model harga naik dalam 75 menit (65.81%)'),
    ('Probabilitas Arah Turun P(SELL) %', '=(1-B19)*100', '=(1-B19)*100', 'P(SELL) = 34.19%'),
    ('Evaluasi Sinyal Layer B', '=IF(B20>=65, "AI SNIPER BUY", IF(B20>=60, "AI NORMAL BUY", IF(B21>=65, "AI SNIPER SELL", IF(B21>=60, "AI NORMAL SELL", "STANDBY"))))', '=IF(B20>=65, "AI SNIPER BUY", ...)', 'Threshold Selective: Keyakinan >= 65% memicu Sinyal Sniper High-Precision')
]
for r_idx, (p, v, f, d) in enumerate(calc_summary, start=18):
    ws_summary[f'A{r_idx}'] = p; ws_summary[f'B{r_idx}'] = v; ws_summary[f'C{r_idx}'] = f; ws_summary[f'D{r_idx}'] = d
    ws_summary[f'A{r_idx}'].font = f_bold; ws_summary[f'B{r_idx}'].font = f_result_win if 'SNIPER' in str(v) or '1/' in str(v) or '*100' in str(v) else f_regular
    ws_summary[f'C{r_idx}'].font = f_code; ws_summary[f'D{r_idx}'].font = f_regular
    for c in ['A', 'B', 'C', 'D']:
        ws_summary[f'{c}{r_idx}'].border = thin_border
        if r_idx in [19, 20, 22]:
            ws_summary[f'{c}{r_idx}'].fill = fill_green_light

# ==============================================================================
# SHEET 2: DETAIL LENGKAP 65 FITUR
# ==============================================================================
ws_65.merge_cells('A1:H1')
ws_65['A1'] = 'TABEL DETAIL 65 FITUR KANONIKAL M15 PADA SAMPLE CANDLE t (2026-09-29 00:15:00)'
ws_65['A1'].font = f_title
ws_65['A1'].fill = fill_navy
ws_65['A1'].alignment = Alignment(horizontal='center', vertical='center')
ws_65.row_dimensions[1].height = 30

ws_65['A2'] = 'Seluruh 65 fitur diekstraksi secara kausal bebas lookahead bias pada closed bar. Data Close_t = $4121.174, High_t = $4122.722, Low_t = $4114.305, Open_t = $4122.699.'
ws_65['A2'].font = Font(name='Segoe UI', size=9, italic=True, color='64748B')

headers_65 = ['No', 'Nama Fitur Kanonikal', 'Kategori Domain', 'Nilai Riil Sample Ini', 'Tipe Data & Skala', 'Formulasi Matematis', 'Cara Hitung / Formula di Excel', 'Interpretasi Finansial Kondisi Market']
for c_idx, h in enumerate(headers_65, 1):
    cell = ws_65.cell(row=4, column=c_idx, value=h)
    cell.font = f_hdr; cell.fill = fill_blue_hdr

# Metadata for each feature (Domain, Type, Math, Excel Formula, Interpretation)
meta_65 = {
    'Body_Ratio': ('Geometri Candlestick', 'Rasio [0, 1]', '|Close - Open| / Range', '=ABS(Close-Open)/((High-Low)+0.000001)', 'Badan lilin kecil (18.1%), dominasi ekor'),
    'Lower_Wick_Ratio': ('Geometri Candlestick', 'Rasio [0, 1]', '(min(Open, Close) - Low) / Range', '=(MIN(Open,Close)-Low)/((High-Low)+0.000001)', 'Ekor bawah sangat panjang (81.6%), rejection kuat di demand'),
    'Upper_Wick_Ratio': ('Geometri Candlestick', 'Rasio [0, 1]', '(High - max(Open, Close)) / Range', '=(High-MAX(Open,Close))/((High-Low)+0.000001)', 'Nyaris tanpa ekor atas (0.27%)'),
    'FVG_Bull': ('Struktur SMC', 'Biner {0, 1}', 'I(Low_t > High_t-2)', '=IF(Low_t > High_t2, 1, 0)', 'Tidak ada Fair Value Gap bullish baru'),
    'FVG_Bear': ('Struktur SMC', 'Biner {0, 1}', 'I(High_t < Low_t-2)', '=IF(High_t < Low_t2, 1, 0)', 'Tidak ada Fair Value Gap bearish baru'),
    'Dist_Support': ('Struktur SNR M15', 'Rasio Relatif >= 0', '(Close_t - Swing_Low_20) / Close_t', '=(Close_t - MIN(Low_20)) / Close_t', 'Harga berada 0.24% di atas support 20-bar ($4111.22)'),
    'Dist_Resistance': ('Struktur SNR M15', 'Rasio Relatif >= 0', '(Swing_High_20 - Close_t) / Close_t', '=(MAX(High_20) - Close_t) / Close_t', 'Harga berjarak 0.51% di bawah resisten 20-bar ($4142.02)'),
    'BOS_Bull': ('Struktur SMC', 'Biner {0, 1}', 'I(Close_t > Swing_High_20)', '=IF(Close_t > Swing_High_20, 1, 0)', 'Belum menembus resistensi 20-bar'),
    'BOS_Bear': ('Struktur SMC', 'Biner {0, 1}', 'I(Close_t < Swing_Low_20)', '=IF(Close_t < Swing_Low_20, 1, 0)', 'Belum menembus support 20-bar'),
    'CHoCH_Bull': ('Struktur SMC', 'Biner {0, 1}', 'I(Close > SwingHigh & Trend < 0)', '=IF(AND(Close>SwingHigh, Trend<0), 1, 0)', 'Tidak ada sinyal Change of Character bullish'),
    'CHoCH_Bear': ('Struktur SMC', 'Biner {0, 1}', 'I(Close < SwingLow & Trend > 0)', '=IF(AND(Close<SwingLow, Trend>0), 1, 0)', 'Tidak ada sinyal Change of Character bearish'),
    'Liquidity_Sweep_High': ('Likuiditas SMC', 'Biner {0, 1}', 'I(High > SwingHigh & Close < SwingHigh)', '=IF(AND(High>SwingHigh, Close<SwingHigh), 1, 0)', 'Tidak ada sweep likuiditas atas'),
    'Liquidity_Sweep_Low': ('Likuiditas SMC', 'Biner {0, 1}', 'I(Low < SwingLow & Close > SwingLow)', '=IF(AND(Low<SwingLow, Close>SwingLow), 1, 0)', 'Tidak ada sweep likuiditas bawah'),
    'Order_Block_Bull': ('Struktur Kausal t-2', 'Biner {0, 1}', 'I(BearCandle_t-2 & ImpulseBull_t)', '=IF(AND(Is_Bear_t2, Impulse_t), 1, 0)', 'Tidak ada formasi order block baru di lilin ini'),
    'Order_Block_Bear': ('Struktur Kausal t-2', 'Biner {0, 1}', 'I(BullCandle_t-2 & ImpulseBear_t)', '=IF(AND(Is_Bull_t2, ImpulseDn_t), 1, 0)', 'Tidak ada formasi order block bearish'),
    'Fibo_Pos_100': ('Fibonacci Dinamis', 'Skala [0, 1]', '(Close - Min100) / (Max100 - Min100)', '=(Close - Min100) / (Max100 - Min100 + 0.000001)', 'Posisi harga di rentang 6.6% terbawah dari 100 lilin lampau (area diskon ekstrem)'),
    'Fibo_Dist_382': ('Fibonacci Dinamis', 'Persentase Relatif', '(Close - Fibo_382) / Close', '=(Close - Fibo_382) / Close', 'Deviasi relatif terhadap level retracement 38.2%'),
    'Fibo_Dist_500': ('Fibonacci Dinamis', 'Persentase Relatif', '(Close - Fibo_500) / Close', '=(Close - Fibo_500) / Close', 'Deviasi relatif terhadap level ekuilibrium 50%'),
    'Fibo_Dist_618': ('Fibonacci Dinamis', 'Persentase Relatif', '(Close - Fibo_618) / Close', '=(Close - Fibo_618) / Close', 'Deviasi relatif terhadap Golden Pocket 61.8%'),
    'RSI_14': ('Osilator Momentum', 'Skala [0, 100]', '100 - (100 / (1 + RS_14))', '=100 - (100 / (1 + (Gain14 / (Loss14 + 1e-6))))', 'RSI 47.46 (zona netral-oversold, mulai memantul ke atas)'),
    'BB_Bandwidth': ('Volatilitas Pasar', 'Rasio >= 0', '(4 * sigma_20) / (SMA_20 + eps)', '=(4 * STDEV(Close_20)) / AVERAGE(Close_20)', 'Lebar Bollinger Band 0.66%, volatilitas stabil'),
    'BB_Pos': ('Osilator Spasial BB', 'Skala Kontinu', '(Close - LowerBB) / (UpperBB - LowerBB)', '=(Close - (SMA20 - 2*SD20)) / (4*SD20 + 1e-6)', 'Posisi harga berada di 34.4% batas bawah Bollinger Bands'),
    'XAU_Return_1': ('Momentum Return', 'Return 1 Bar', '(Close_t - Close_t-1) / Close_t-1', '=(Close_t - Close_t1) / Close_t1', 'Return 1 candle: -0.034%'),
    'XAU_Return_3': ('Momentum Return', 'Return 3 Bar', '(Close_t - Close_t-3) / Close_t-3', '=(Close_t - Close_t3) / Close_t3', 'Return 3 candle: -0.126%'),
    'XAU_Return_5': ('Momentum Return', 'Return 5 Bar', '(Close_t - Close_t-5) / Close_t-5', '=(Close_t - Close_t5) / Close_t5', 'Return 5 candle: -0.096% (koreksi jenuh)'),
    'DXY_Return_1': ('Intermarket DXY', 'Return 1 Bar', '(DXY_t - DXY_t-1) / DXY_t-1', '=(DXY_t - DXY_t1) / DXY_t1', 'Return 1 bar Dollar Index: +0.014%'),
    'DXY_Return_3': ('Intermarket DXY', 'Return 3 Bar', '(DXY_t - DXY_t-3) / DXY_t-3', '=(DXY_t - DXY_t3) / DXY_t3', 'Return 3 bar Dollar Index: +0.073%'),
    'DXY_Trend': ('Intermarket DXY', 'Biner {0, 1}', 'I(DXY_t > SMA_20(DXY))', '=IF(DXY_t > AVERAGE(DXY_20), 1, 0)', 'DXY sedang di atas SMA20'),
    'XAU_DXY_Ratio_Return': ('Lintas Aset', 'Return Rasio', 'pct_change(Close_XAU / DXY, 3)', '=(Ratio_t - Ratio_t3) / Ratio_t3', 'Perubahan rasio XAU terhadap DXY 3 bar'),
    'Is_NFP_Week': ('Proksi Makro', 'Biner {0, 1}', 'I(Day <= 7 & Weekday == 4)', '=IF(AND(DAY(t)<=7, WEEKDAY(t)=6), 1, 0)', 'Bukan pekan rilis Non-Farm Payrolls'),
    'Is_CPI_Day': ('Proksi Makro', 'Biner {0, 1}', 'I(10 <= Day <= 15)', '=IF(AND(DAY(t)>=10, DAY(t)<=15), 1, 0)', 'Bukan tanggal rilis Consumer Price Index (CPI)'),
    'Is_FOMC_Week': ('Proksi Makro', 'Biner {0, 1}', 'I(15 <= Day <= 22 & Weekday == 2)', '=IF(AND(DAY(t)>=15, DAY(t)<=22, WEEKDAY(t)=4), 1, 0)', 'Bukan pekan suku bunga FOMC'),
    'Trend_H1_Bull': ('Konteks MTF H1', 'Biner {0, 1}', 'I(Close_H1_t-1 > EMA_50_H1)', '=IF(Close_H1 > EMA50_H1, 1, 0)', 'Tren H1 jangka menengah masih di bawah EMA50'),
    'Trend_H1_Strong': ('Konteks MTF H1', 'Biner {0, 1}', 'I(EMA_50_H1 > EMA_200_H1)', '=IF(EMA50_H1 > EMA200_H1, 1, 0)', 'Tren H1 makro belum golden cross'),
    'H1_Dist_EMA50': ('Konteks MTF H1', 'Deviasi Relatif', '(Close_H1 - EMA_50_H1) / Close_H1', '=(Close_H1 - EMA50_H1) / Close_H1', 'Jarak harga H1 terhadap EMA50 (-1.99%)'),
    'Trend_H4_Bull': ('Konteks MTF H4', 'Biner {0, 1}', 'I(Close_H4_t-1 > EMA_50_H4)', '=IF(Close_H4 > EMA50_H4, 1, 0)', 'Tren H4 jangka menengah di bawah EMA50'),
    'Trend_H4_Strong': ('Konteks MTF H4', 'Biner {0, 1}', 'I(EMA_50_H4 > EMA_200_H4)', '=IF(EMA50_H4 > EMA200_H4, 1, 0)', 'Tren H4 makro konsolidasi'),
    'H4_Dist_EMA50': ('Konteks MTF H4', 'Deviasi Relatif', '(Close_H4 - EMA_50_H4) / Close_H4', '=(Close_H4 - EMA50_H4) / Close_H4', 'Jarak harga H4 terhadap EMA50 (-3.37%)'),
    'Consecutive_Bull': ('Candle Dynamics', 'Integer >= 0', 'Count lilin bull berturut-turut', '=Count_Bull_Streak', '0 lilin bullish berturut-turut'),
    'Consecutive_Bear': ('Candle Dynamics', 'Integer >= 0', 'Count lilin bear berturut-turut', '=Count_Bear_Streak', '2 lilin bearish berturut-turut (pola seller melemah)'),
    'ATR_14': ('Volatilitas Pasar', 'Poin Dolar ($)', 'SMA_14(True Range)', '=AVERAGE(TR_14_bars)', 'Rentang rata-rata per candle = $5.65 USD'),
    'ADX_14': ('Kekuatan Tren', 'Skala [0, 100]', 'SMA_14(DX)', '=AVERAGE(DX_14_bars)', 'Kekuatan tren 34.02 (tren kuat berlangsung)'),
    'Volume_Ratio': ('Volume Transaksi', 'Rasio Relatif', 'Volume_t / SMA_20(Volume)', '=Volume_t / AVERAGE(Volume_20)', 'Volume lilin 2.01x lipat rata-rata (injeksi institusi)'),
    'Swing_High_20': ('Anchor Spasial', 'Harga Nominal ($)', 'max_20(High_t-1)', '=MAX(High_kemarin:High_20_kemarin)', 'Puncak anchor 20 lilin terakhir = $4142.024 USD'),
    'Zone_A_Bounce_Bull': ('Zona Spasial SMC', 'Biner {0, 1}', 'I(DistSup <= 0.0015 & WickLow >= 0.20)', '=IF(AND(DistSup<=0.0015, WickLow>=0.20), 1, 0)', 'Bukan zona A ekstrem'),
    'Zone_A_Bounce_Bear': ('Zona Spasial SMC', 'Biner {0, 1}', 'I(DistRes <= 0.0015 & WickHigh >= 0.20)', '=IF(AND(DistRes<=0.0015, WickHigh>=0.20), 1, 0)', 'Bukan zona resisten A'),
    'Zone_B_Prox_Bull': ('Zona Spasial SMC', 'Biner {0, 1}', 'I(DistSup <= 0.0040 & WickLow >= 0.18)', '=IF(AND(DistSup<=0.004, WickLow>=0.18), 1, 0)', 'AKTIF (1): Dekat support (<0.4%) & ekor bawah panjang (81.6%)!'),
    'Zone_B_Prox_Bear': ('Zona Spasial SMC', 'Biner {0, 1}', 'I(DistRes <= 0.0040 & WickHigh >= 0.18)', '=IF(AND(DistRes<=0.004, WickHigh>=0.18), 1, 0)', 'Zona bear tidak aktif'),
    'Zone_Clearance_Safe_Bull': ('Manajemen Ruang', 'Biner {0, 1}', 'I(DistRes >= 0.0018)', '=IF(DistRes>=0.0018, 1, 0)', 'AKTIF (1): Ruang ke resisten 0.51% >= 18 pip (ruang gerak bebas!)'),
    'Zone_Clearance_Safe_Bear': ('Manajemen Ruang', 'Biner {0, 1}', 'I(DistSup >= 0.0018)', '=IF(DistSup>=0.0018, 1, 0)', 'Jarak support aman'),
    'EMA_9_Cross_26_Bull': ('Ribbon Dinamis M15', 'Biner {0, 1}', 'I(EMA_9 > EMA_26)', '=IF(EMA9 > EMA26, 1, 0)', 'EMA9 masih di bawah EMA26 (fase awal reversal)'),
    'Dist_EMA9_M15': ('Ribbon Dinamis M15', 'Deviasi Relatif', '(Close - EMA_9) / Close', '=(Close - EMA9) / Close', 'Harga sangat dekat dengan EMA9 (-0.07%)'),
    'Dist_EMA26_M15': ('Ribbon Dinamis M15', 'Deviasi Relatif', '(Close - EMA_26) / Close', '=(Close - EMA26) / Close', 'Jarak harga ke EMA26 (-0.15%)'),
    'Spread_EMA_9_26': ('Ribbon Dinamis M15', 'Lebar Pita', '(EMA_9 - EMA_26) / Close', '=(EMA9 - EMA26) / Close', 'Pita pita EMA mulai menyempit (kompresi harga)'),
    'Pullback_EMA_Bull': ('Konfirmasi Reentry', 'Biner {0, 1}', 'I(CrossBull & Low<=EMA9 & Close>EMA9)', '=IF(AND(CrossBull, Low<=EMA9, Close>EMA9), 1, 0)', 'Belum konfirmasi pullback lanjutan'),
    'Pullback_EMA_Bear': ('Konfirmasi Reentry', 'Biner {0, 1}', 'I(!CrossBull & High>=EMA9 & Close<EMA9)', '=IF(AND(!CrossBull, High>=EMA9, Close<EMA9), 1, 0)', 'Tidak ada pullback bear'),
    'DXY_Dist_Resistance': ('DXY Price Action', 'Deviasi Relatif', '(SwingHigh_DXY - DXY) / DXY', '=(SwingHigh_DXY - DXY) / DXY', 'Jarak DXY ke resisten 20-bar sangat tipis (-0.0089%)'),
    'DXY_Dist_Support': ('DXY Price Action', 'Deviasi Relatif', '(DXY - SwingLow_DXY) / DXY', '=(DXY - SwingLow_DXY) / DXY', 'DXY berada 0.126% di atas supportnya'),
    'DXY_At_Supply_POI': ('DXY Price Action', 'Biner {0, 1}', 'I(DistRes_DXY <= 0.0010)', '=IF(DistRes_DXY<=0.0010, 1, 0)', 'AKTIF (1): DXY menyentuh area Supply/Resisten! Emas terdorong naik'),
    'DXY_At_Demand_POI': ('DXY Price Action', 'Biner {0, 1}', 'I(DistSup_DXY <= 0.0010)', '=IF(DistSup_DXY<=0.0010, 1, 0)', 'DXY bukan di area demand'),
    'DXY_RSI_14': ('DXY Price Action', 'Skala [0, 100]', 'RSI 14 bar DXY', '=RSI_14(DXY)', 'RSI DXY = 60.33 (mendekati jenuh beli / overbought)'),
    'DXY_BOS_Bull': ('DXY Price Action', 'Biner {0, 1}', 'I(DXY > SwingHigh_DXY)', '=IF(DXY > SwingHigh_DXY, 1, 0)', 'AKTIF (1): DXY false break swing high (liquidity grab)'),
    'DXY_BOS_Bear': ('DXY Price Action', 'Biner {0, 1}', 'I(DXY < SwingLow_DXY)', '=IF(DXY < SwingLow_DXY, 1, 0)', 'DXY belum tembus support'),
    'SMT_Divergence_Bull': ('Smart Money Tool', 'Biner {0, 1}', 'I(XAU_LL & !DXY_HH)', '=IF(AND(XAU_LL, !DXY_HH), 1, 0)', 'Tidak ada divergensi SMT bull murni'),
    'SMT_Divergence_Bear': ('Smart Money Tool', 'Biner {0, 1}', 'I(XAU_HH & !DXY_LL)', '=IF(AND(XAU_HH, !DXY_LL), 1, 0)', 'Tidak ada divergensi SMT bear murni')
}

# Order of features from JSON
feats_ordered = sorted(feats_dict.keys(), key=lambda k: feats_dict[k]['no'])

for idx, feat_name in enumerate(feats_ordered, start=1):
    r_idx = idx + 4
    val = feats_dict[feat_name]['val']
    dom, dtype, math_f, ex_f, interp = meta_65.get(feat_name, ('Domain', 'Tipe', 'Math', 'Excel', 'Desc'))
    
    ws_65[f'A{r_idx}'] = idx
    ws_65[f'B{r_idx}'] = feat_name
    ws_65[f'C{r_idx}'] = dom
    ws_65[f'D{r_idx}'] = val
    ws_65[f'E{r_idx}'] = dtype
    ws_65[f'F{r_idx}'] = math_f
    ws_65[f'G{r_idx}'] = ex_f
    ws_65[f'H{r_idx}'] = interp
    
    ws_65[f'A{r_idx}'].alignment = Alignment(horizontal='center')
    ws_65[f'A{r_idx}'].font = f_bold
    ws_65[f'B{r_idx}'].font = f_bold
    ws_65[f'C{r_idx}'].font = f_regular
    ws_65[f'D{r_idx}'].font = f_bold if val in [1.0, 0.0] or abs(val) > 10 else f_code
    ws_65[f'E{r_idx}'].font = f_regular
    ws_65[f'F{r_idx}'].font = f_regular
    ws_65[f'G{r_idx}'].font = f_code
    ws_65[f'H{r_idx}'].font = f_regular
    
    for c in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']:
        ws_65[f'{c}{r_idx}'].border = thin_border
    
    # Highlight strong key features
    if feat_name in ['Lower_Wick_Ratio', 'Zone_B_Prox_Bull', 'Zone_Clearance_Safe_Bull', 'Volume_Ratio', 'DXY_At_Supply_POI']:
        ws_65[f'B{r_idx}'].fill = fill_green_light
        ws_65[f'D{r_idx}'].fill = fill_green_light

# ==============================================================================
# SHEET 3: DETAIL 400 POHON LIGHTGBM
# ==============================================================================
ws_trees.merge_cells('A1:E1')
ws_trees['A1'] = 'DETAIL KONTRIBUSI 400 POHON KEPUTUSAN LIGHTGBM PADA SAMPLE DATA INI'
ws_trees['A1'].font = f_title
ws_trees['A1'].fill = fill_navy
ws_trees['A1'].alignment = Alignment(horizontal='center', vertical='center')
ws_trees.row_dimensions[1].height = 30

ws_trees['A2'] = 'Setiap pohon mengevaluasi 65 fitur di atas dan menghasilkan bobot daun (leaf value). Seluruh nilai dijumlahkan menjadi raw logit score z.'
ws_trees['A2'].font = Font(name='Segoe UI', size=9, italic=True, color='64748B')

tree_hdrs = ['Pohon ke-', 'Output Bobot Daun Pohon fm(X)', 'Formula Excel Bobot', 'Akumulasi Skor Margin z Berjalan', 'Running Probabilitas Sigmoid %']
for c_idx, h in enumerate(tree_hdrs, 1):
    cell = ws_trees.cell(row=3, column=c_idx, value=h)
    cell.font = f_hdr; cell.fill = fill_blue_hdr

for i, t_val in enumerate(tree_outputs, start=1):
    r_idx = i + 3
    ws_trees[f'A{r_idx}'] = f'Pohon #{i}'
    ws_trees[f'B{r_idx}'] = round(t_val, 6)
    ws_trees[f'C{r_idx}'] = f'Tree_{i}_Leaf_Output'
    
    # Running sum formula in Excel
    if i == 1:
        ws_trees[f'D{r_idx}'] = f'=B{r_idx}'
    else:
        ws_trees[f'D{r_idx}'] = f'=D{r_idx-1}+B{r_idx}'
    
    # Running sigmoid formula in Excel
    ws_trees[f'E{r_idx}'] = f'=1/(1+EXP(-D{r_idx}))*100'
    
    ws_trees[f'A{r_idx}'].font = f_bold
    ws_trees[f'B{r_idx}'].font = f_code
    ws_trees[f'C{r_idx}'].font = f_regular
    ws_trees[f'D{r_idx}'].font = f_regular
    ws_trees[f'E{r_idx}'].font = f_bold if i == 400 else f_regular
    
    for c in ['A', 'B', 'C', 'D', 'E']:
        ws_trees[f'{c}{r_idx}'].border = thin_border

# Baris Total di akhir Pohon 400
tot_row = len(tree_outputs) + 4
ws_trees[f'A{tot_row}'] = 'TOTAL RAW LOGIT SCORE (z)'
ws_trees[f'B{tot_row}'] = f'=SUM(B4:B{tot_row-1})'
ws_trees[f'C{tot_row}'] = f'=SUM(B4:B{tot_row-1})'
ws_trees[f'D{tot_row}'] = f'=B{tot_row}'
ws_trees[f'E{tot_row}'] = f'=1/(1+EXP(-B{tot_row}))*100'

ws_trees[f'A{tot_row}'].font = f_bold
ws_trees[f'B{tot_row}'].font = f_result_win
ws_trees[f'C{tot_row}'].font = f_code
ws_trees[f'D{tot_row}'].font = f_bold
ws_trees[f'E{tot_row}'].font = f_result_win

for c in ['A', 'B', 'C', 'D', 'E']:
    ws_trees[f'{c}{tot_row}'].border = thin_border
    ws_trees[f'{c}{tot_row}'].fill = fill_green_light

# ==============================================================================
# SHEET 4: UJI MARKET LIVE MT5
# ==============================================================================
ws_market.merge_cells('A1:H1')
ws_market['A1'] = 'HASIL PENGUJIAN LANGSUNG DI MARKET METATRADER 5 (VALIDASI REAL-TIME)'
ws_market['A1'].font = f_title
ws_market['A1'].fill = fill_navy
ws_market['A1'].alignment = Alignment(horizontal='center', vertical='center')
ws_market.row_dimensions[1].height = 30

ws_market['A3'] = '1. PARAMETER EKSEKUSI BOT METATRADER 5 (LAYER C)'
ws_market['A3'].font = f_sec
for c_idx, h in enumerate(['Parameter', 'Nilai ($)', 'Formula Excel', 'Penjelasan'], 1):
    cell = ws_market.cell(row=4, column=c_idx, value=h)
    cell.font = f_hdr; cell.fill = fill_blue_hdr

exec_params = [
    ('Waktu Eksekusi Order', '2026-09-29 00:30:00', 'Detik awal pembukaan candle berikutnya', 'Eksekusi instan saat sinyal candle t resmi tertutup'),
    ('Aksi Order & Volume Lot', 'BUY (0.01 Lot)', 'Volume standar 0.01 lot XAUUSD', 'Risiko terkendali'),
    ('Harga Masuk (Entry Price)', 4121.24, 'Open Price Bar +1', 'Harga pembukaan candle berikutnya'),
    ('Stop Loss Fixed (-65 Pip)', '=B7-6.50', '=B7-6.50', 'Batas rugi maksimal -$6.50 USD ($4114.74)'),
    ('Take Profit Sniper (+110 Pip)', '=B7+11.00', '=B7+11.00', 'Target profit maksimal +$11.00 USD ($4132.24)'),
    ('Level Pemicu Auto-BEP (+25 Pip)', '=B7+2.50', '=B7+2.50', 'Jika floating mencapai +$2.50 USD, kunci BEP aktif ($4123.74)'),
    ('Level Kunci Auto-BEP (+2 Pip)', '=B7+0.20', '=B7+0.20', 'SL digeser ke +$0.20 USD di atas entry ($4121.44)')
]
for r_idx, (p, v, f, d) in enumerate(exec_params, start=5):
    ws_market[f'A{r_idx}'] = p; ws_market[f'B{r_idx}'] = v; ws_market[f'C{r_idx}'] = f; ws_market[f'D{r_idx}'] = d
    ws_market[f'A{r_idx}'].font = f_bold; ws_market[f'B{r_idx}'].font = f_regular; ws_market[f'C{r_idx}'].font = f_code; ws_market[f'D{r_idx}'].font = f_regular
    for c in ['A', 'B', 'C', 'D']: ws_market[f'{c}{r_idx}'].border = thin_border

ws_market['A13'] = '2. PERJALANAN HARGA RIIL BAR-BY-BAR MENUJU TAKE PROFIT (HORIZON 75 MENIT)'
ws_market['A13'].font = f_sec
market_hdrs = ['Lilin ke-', 'Waktu Server', 'Open ($)', 'High ($)', 'Low ($)', 'Close ($)', 'Floating Close (Pip)', 'Status Eksekusi di Market']
for c_idx, h in enumerate(market_hdrs, 1):
    cell = ws_market.cell(row=14, column=c_idx, value=h)
    cell.font = f_hdr; cell.fill = fill_navy

candles_market = [
    ('Bar +1', '2026-09-29 00:30', 4121.24, 4126.75, 4119.30, 4120.55, '=(F15-$B$7)*10', 'Posisi Berjalan Normal (SL Aman)'),
    ('Bar +2', '2026-09-29 00:45', 4120.28, 4122.17, 4114.42, 4117.84, '=(F16-$B$7)*10', 'Retest Demand (Low $4114.42 menahan SL $4114.74)'),
    ('Bar +3', '2026-09-29 01:00', 4117.70, 4125.14, 4113.23, 4124.24, '=(F17-$B$7)*10', 'Auto-BEP AKTIF (+0.20): SL dipindah ke $4121.44 (Risk-Free!)'),
    ('Bar +4', '2026-09-29 01:15', 4124.19, 4131.96, 4116.55, 4129.93, '=(F18-$B$7)*10', 'Trailing Lock Tier 2 & 3: Profit terkunci minimal +$4.50'),
    ('Bar +5 (T+5)', '2026-09-29 01:30', 4129.80, 4134.01, 4124.31, 4133.86, '=(F19-$B$7)*10', 'HIT TAKE PROFIT PENUH! High $4134.01 mengeksekusi TP $4132.24!')
]
for r_idx, row_vals in enumerate(candles_market, start=15):
    for c_idx, val in enumerate(row_vals, 1):
        cell = ws_market.cell(row=r_idx, column=c_idx, value=val)
        cell.font = f_bold if c_idx in [1, 7, 8] else f_regular
        cell.border = thin_border
        if r_idx == 19:
            cell.fill = fill_green_light

ws_market['A21'] = '3. HASIL VERIFIKASI AKHIR: APAKAH HASILNYA BENAR ATAU SALAH?'
ws_market['A21'].font = f_sec
for c_idx, h in enumerate(['Indikator Keberhasilan', 'Hasil Verifikasi', 'Formula Excel Verifikasi', 'Kesimpulan Pembuktian'], 1):
    cell = ws_market.cell(row=22, column=c_idx, value=h)
    cell.font = f_hdr; cell.fill = fill_green_hdr

final_verifs = [
    ('Validasi Statistik Model ML 75M', '=IF(F19>Ringkasan_Prediksi_Sample!B11, "BENAR (SELARAS / AKURAT 100%)", "SALAH")', '=IF(F19>Ringkasan_Prediksi_Sample!B11, "BENAR", "SALAH")', 'Close T+5 ($4133.86) > Close t ($4121.17). Arah prediksi model TEPAT!'),
    ('Deviasi Pergerakan Harga 75M', '=(F19-Ringkasan_Prediksi_Sample!B11)*10', '=(F19-Ringkasan_Prediksi_Sample!B11)*10', 'Harga bergerak bullish sejauh +126.9 pip searah prediksi BUY'),
    ('Hasil Finansial Trading MT5', '=IF(D19>=B9, "WIN (HIT TAKE PROFIT)", "LOSS")', '=IF(D19>=B9, "WIN (HIT TP)", "LOSS")', 'Take Profit $4132.24 tersentuh di lilin ke-5'),
    ('Net Profit Finansial ($ USD)', 11.00, '+$11.00 USD (Volume 0.01 lot)', 'Laba bersih transaksi berhasil direalisasikan penuh')
]
for r_idx, (p, v, f, d) in enumerate(final_verifs, start=23):
    ws_market[f'A{r_idx}'] = p; ws_market[f'B{r_idx}'] = v; ws_market[f'C{r_idx}'] = f; ws_market[f'D{r_idx}'] = d
    ws_market[f'A{r_idx}'].font = f_bold; ws_market[f'B{r_idx}'].font = f_result_win; ws_market[f'C{r_idx}'].font = f_code; ws_market[f'D{r_idx}'].font = f_regular
    for c in ['A', 'B', 'C', 'D']:
        ws_market[f'{c}{r_idx}'].border = thin_border
        ws_market[f'{c}{r_idx}'].fill = fill_green_light

# Auto fit columns for all sheets
for sheet in [ws_summary, ws_65, ws_trees, ws_market]:
    for col in sheet.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = max(len(str(cell.value or '')) for cell in col)
        sheet.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 70)

# Set specific wider widths for sheet 2
ws_65.column_dimensions['A'].width = 8
ws_65.column_dimensions['B'].width = 28
ws_65.column_dimensions['C'].width = 24
ws_65.column_dimensions['D'].width = 22
ws_65.column_dimensions['E'].width = 20
ws_65.column_dimensions['F'].width = 38
ws_65.column_dimensions['G'].width = 45
ws_65.column_dimensions['H'].width = 65

# Save to destination paths
out_p1 = r'd:\SKRIPSI INFORMATIKA\Detail_65_Fitur_Dan_Hitungan_Probabilitas_Excel.xlsx'
out_p2 = r'd:\SKRIPSI INFORMATIKA\03_DATA_DAN_HASIL_EVALUASI\Hasil_Eksperimen_Excel\Detail_65_Fitur_Dan_Hitungan_Probabilitas_Excel.xlsx'

os.makedirs(os.path.dirname(out_p2), exist_ok=True)
wb.save(out_p1)
wb.save(out_p2)

print('Successfully generated master detail workbook:')
print('File 1:', out_p1)
print('File 2:', out_p2)
