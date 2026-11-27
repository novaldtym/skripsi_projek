import os
import sys
import datetime
import pandas as pd
import numpy as np
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import MetaTrader5 as mt5

sys.path.append(r'd:\SKRIPSI INFORMATIKA')
from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

def build_excel_revisi():
    print("Menghubungkan ke MetaTrader 5...")
    if not mt5.initialize():
        print(f"Gagal koneksi MT5: {mt5.last_error()}")
        sys.exit(1)

    print("Mengambil data M15, H1, H4, dan DXY dari MT5...")
    rates_m15 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, 1000)
    rates_h1  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 1000)
    rates_h4  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 1000)
    rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 1000)

    df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
    df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
    df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
    df_x = pd.DataFrame(rates_dxy); df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

    df_feats = extract_65_features(df_m, df_1, df_4, df_x)
    mt5.shutdown()

    # Timestamps candle penutupan:
    # Kasus 1: Trade #32 (Penutupan bar 20:15 WIB / 13:00 Server Time) -> WIN 75M Selaras
    # Kasus 2: Trade #37 (Penutupan bar 21:30 WIB / 14:15 Server Time) -> WIN 75M Gagal (Layer C Lock)
    # Kasus 3: Trade #35 (Penutupan bar 21:00 WIB / 13:45 Server Time) -> LOSS 75M Gagal (Hit Stop Loss)
    ts_case1 = '2026-10-15 13:00:00'
    ts_case2 = '2026-10-15 14:15:00'
    ts_case3 = '2026-10-15 13:45:00'

    row_c1 = df_feats.loc[ts_case1]
    row_c2 = df_feats.loc[ts_case2]
    row_c3 = df_feats.loc[ts_case3]

    # Ekstrak 65 fitur
    feats_c1 = [float(row_c1[f]) for f in FEATURES_65]
    feats_c2 = [float(row_c2[f]) for f in FEATURES_65]
    feats_c3 = [float(row_c3[f]) for f in FEATURES_65]

    wb = openpyxl.Workbook()

    # Setup styles
    font_title = Font(name='Segoe UI', size=12, bold=True, color='FFFFFF')
    font_sec = Font(name='Segoe UI', size=10, bold=True, color='1E3A8A')
    font_hdr = Font(name='Segoe UI', size=9, bold=True, color='FFFFFF')
    font_cell = Font(name='Segoe UI', size=9)
    font_cell_bold = Font(name='Segoe UI', size=9, bold=True)
    font_code = Font(name='Consolas', size=9, color='047857', bold=True)

    fill_navy = PatternFill('solid', fgColor='1E3A8A')
    fill_blue_hdr = PatternFill('solid', fgColor='2563EB')
    fill_teal_hdr = PatternFill('solid', fgColor='0D9488')
    fill_green_light = PatternFill('solid', fgColor='D1FAE5')
    fill_amber_light = PatternFill('solid', fgColor='FEF3C7')
    fill_red_light = PatternFill('solid', fgColor='FEE2E2')
    fill_gray_light = PatternFill('solid', fgColor='F8FAFC')
    fill_zebra = PatternFill('solid', fgColor='F1F5F9')

    thin_border = Border(
        left=Side(style='thin', color='CBD5E1'),
        right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='thin', color='CBD5E1')
    )

    # =========================================================================
    # TAB 1: 3 ROW DATA DENGAN 65 FITUR LENGKAP
    # =========================================================================
    ws1 = wb.active
    ws1.title = "3_Kasus_Data_Row_65F"

    meta_cols = [
        "No_Studi_Kasus",
        "Kategori_Kasus",
        "Trade_Ke",
        "Ticket_MT5",
        "Waktu_Sinyal_WIB",
        "Waktu_Bar_MT5",
        "Aksi_Model",
        "Harga_Open_Bar",
        "Harga_High_Bar",
        "Harga_Low_Bar",
        "Harga_Close_Bar",
        "Harga_Entry_MT5",
        "SL_Awal",
        "TP_Awal",
        "Waktu_Exit_WIB",
        "Harga_Exit_MT5",
        "Profit_USD",
        "Hasil_Trade",
        "Mekanisme_Exit_Layer_C",
        "Harga_Close_75M",
        "Validasi_Model_75M",
        "Status_Keselarasan_75M",
        "Faktor_Evaluasi_Sistem",
        "Logit_Score_F_X",
        "Prob_BUY_Pct",
        "Prob_SELL_Pct",
        "Confidence_Pct",
        "Status_Layer_B"
    ]

    # Buat nama kolom 65 fitur dengan prefix nomor: x01_Body_Ratio s/d x65_Is_FOMC_Week
    feat_cols = [f"x{i+1:02d}_{f}" for i, f in enumerate(FEATURES_65)]
    all_headers = meta_cols + feat_cols
    total_cols = len(all_headers)
    last_col_letter = get_column_letter(total_cols)

    # Header Title
    ws1.merge_cells(f'A1:{last_col_letter}1')
    ws1['A1'] = "DATASET REVISI SEKSI 8: TIGA STUDI KASUS EMPIRIS MODEL LIGHTGBM V5.2 (HARGA EMAS REAL $4,000-AN & 65 FITUR LENGKAP)"
    ws1['A1'].font = font_title
    ws1['A1'].fill = fill_navy
    ws1['A1'].alignment = Alignment(horizontal='center', vertical='center')
    ws1.row_dimensions[1].height = 28

    # Tulis Headers di Row 2
    ws1.row_dimensions[2].height = 26
    for col_idx, h in enumerate(all_headers, start=1):
        cell = ws1.cell(row=2, column=col_idx, value=h)
        cell.font = font_hdr
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        if col_idx <= len(meta_cols):
            cell.fill = fill_blue_hdr
        else:
            cell.fill = fill_teal_hdr
        cell.border = thin_border

    # Data Kasus 1: Trade #32 (Berhasil & 75M Selaras)
    data_case1_meta = [
        "Kasus 1",
        "BERHASIL: Prediksi 75 Menit Selaras & Hit Take Profit",
        32,
        2694356172,
        "2026-10-15 20:15:00",
        "2026-10-15 13:00:00",
        "BUY",
        float(row_c1['open']),
        float(row_c1['high']),
        float(row_c1['low']),
        float(row_c1['close']),
        4158.092,
        4151.590,
        4166.590,
        "2026-10-15 20:17:20",
        4166.590,
        8.50,
        "WIN",
        "Hit Take Profit (TP Adaptif RRR 1:1.31)",
        4165.970,
        "BERHASIL (SELARAS)",
        "SELARAS (Close 75M $4165.97 > Entry $4158.09)",
        "Akurasi Sinyal AI + Momentum Bullish SMT",
        0.5928,
        64.40,
        35.60,
        64.40,
        "LOLOS (Conf 64.4% >= 60% & Spread <= 35)"
    ]
    row_1_full = data_case1_meta + feats_c1

    # Data Kasus 2: Trade #37 (Gagal 75 Menit tapi Tetap Profit via Layer C)
    data_case2_meta = [
        "Kasus 2",
        "GAGAL 75M: Prediksi Tidak Selaras tetapi Tetap Profit via Layer C",
        37,
        2694963697,
        "2026-10-15 21:30:01",
        "2026-10-15 14:15:00",
        "BUY",
        float(row_c2['open']),
        float(row_c2['high']),
        float(row_c2['low']),
        float(row_c2['close']),
        4157.388,
        4150.890,
        4165.890,
        "2026-10-15 21:42:55",
        4161.890,
        4.50,
        "WIN",
        "Trailing Lock Tier 3 (+ $4.50 USD Locked)",
        4156.810,
        "GAGAL (TIDAK SELARAS)",
        "TIDAK SELARAS (Close 75M $4156.81 < Entry $4157.39)",
        "Proteksi Layer C (Tier 3 Lock Mengunci Profit Puncak)",
        0.4263,
        60.50,
        39.50,
        60.50,
        "LOLOS (Conf 60.5% >= 60% & Spread <= 35)"
    ]
    row_2_full = data_case2_meta + feats_c2

    # Data Kasus 3: Trade #35 (Gagal Prediksi & Tidak Selaras, Hit Stop Loss)
    data_case3_meta = [
        "Kasus 3",
        "SALAH & TIDAK SEARAH: Prediksi Gagal 75M & Hit Stop Loss",
        35,
        2694740843,
        "2026-10-15 21:00:00",
        "2026-10-15 13:45:00",
        "BUY",
        float(row_c3['open']),
        float(row_c3['high']),
        float(row_c3['low']),
        float(row_c3['close']),
        4155.448,
        4149.010,
        4166.510,
        "2026-10-15 21:10:15",
        4149.010,
        -6.44,
        "LOSS",
        "Hit Stop Loss (Disiplin Proteksi Modal Layer C -$6.50)",
        4149.000,
        "GAGAL (TIDAK SELARAS)",
        "TIDAK SELARAS (Close 75M $4149.00 << Entry $4155.45)",
        "Disiplin Layer C (Fixed SL Membatasi Rugi & Anti-MC)",
        0.6367,
        65.40,
        34.60,
        65.40,
        "LOLOS (Conf 65.4% >= 65% Sniper & Spread <= 35)"
    ]
    row_3_full = data_case3_meta + feats_c3

    # Tulis Row 3, 4, 5
    case_rows = [
        (3, row_1_full, fill_green_light),
        (4, row_2_full, fill_amber_light),
        (5, row_3_full, fill_red_light)
    ]

    for r_idx, r_data, r_fill in case_rows:
        ws1.row_dimensions[r_idx].height = 22
        
        for c_idx, val in enumerate(r_data, start=1):
            cell = ws1.cell(row=r_idx, column=c_idx, value=val)
            cell.font = font_cell
            cell.border = thin_border
            
            # Formatting
            if isinstance(val, float):
                if c_idx in [8, 9, 10, 11, 12, 13, 14, 16, 20]:
                    cell.number_format = '#,##0.000'
                elif c_idx in [17]:
                    cell.number_format = '$#,##0.00'
                elif c_idx in [24]:
                    cell.number_format = '+0.0000;-0.0000;0.0000'
                elif c_idx in [25, 26, 27]:
                    cell.number_format = '0.0"%"'
                else:
                    cell.number_format = '0.0000'
            elif isinstance(val, int) and c_idx not in [3, 4]:
                cell.number_format = '0'

            # Warnai kolom status khusus
            if c_idx in [2, 18, 21, 22]:
                cell.fill = r_fill
                cell.font = font_cell_bold
                cell.alignment = Alignment(horizontal='center', vertical='center')
            else:
                cell.alignment = Alignment(horizontal='center' if isinstance(val, (int, float)) and c_idx > 6 else 'left', vertical='center')

    # Auto width kolom
    for col in ws1.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws1.column_dimensions[col_letter].width = max(max_len + 3, 11)

    # =========================================================================
    # TAB 2: KAMUS KOMPILASI 65 FITUR & PERBANDINGAN NILAI KASUS 1, 2, DAN 3
    # =========================================================================
    ws2 = wb.create_sheet("Kamus_Kompilasi_65_Fitur")
    ws2.merge_cells('A1:H1')
    ws2['A1'] = "KAMUS FORMULA & PERBANDINGAN NILAI 65 FITUR (KASUS 1 BERHASIL VS KASUS 2 TETAP PROFIT VS KASUS 3 LOSS)"
    ws2['A1'].font = font_title
    ws2['A1'].fill = fill_navy
    ws2['A1'].alignment = Alignment(horizontal='center', vertical='center')
    ws2.row_dimensions[1].height = 28

    headers_k2 = [
        "No",
        "Nama Fitur Kanonikal",
        "Kelompok Fitur",
        "Nilai Kasus 1 (Trade #32)",
        "Nilai Kasus 2 (Trade #37)",
        "Nilai Kasus 3 (Trade #35)",
        "Formula Matematis Kausal",
        "Makna Akademis & Interpretasi Pasar"
    ]
    ws2.row_dimensions[2].height = 24
    for c_idx, h in enumerate(headers_k2, start=1):
        cell = ws2.cell(row=2, column=c_idx, value=h)
        cell.font = font_hdr
        cell.fill = fill_blue_hdr
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = thin_border

    feature_meta_map = {
        'Body_Ratio': ('K1: Geometri Lilin M15', '|Close - Open| / (High - Low + 1e-6)', 'Mengukur rasio ketebalan badan candle terhadap range penuh.'),
        'Lower_Wick_Ratio': ('K1: Geometri Lilin M15', '(min(Open, Close) - Low) / (High - Low + 1e-6)', 'Ekor bawah panjang menunjukkan buying rejection yang kuat di area demand.'),
        'Upper_Wick_Ratio': ('K1: Geometri Lilin M15', '(High - max(Open, Close)) / (High - Low + 1e-6)', 'Ekor atas panjang menunjukkan selling rejection di area supply.'),
        'FVG_Bull': ('K2: Smart Money Concepts (SMC)', 'I(Low_t > High_{t-2})', 'Imbalance Fair Value Gap Bullish yang belum terisi.'),
        'FVG_Bear': ('K2: Smart Money Concepts (SMC)', 'I(High_t < Low_{t-2})', 'Imbalance Fair Value Gap Bearish yang belum terisi.'),
        'Dist_Support': ('K2: Smart Money Concepts (SMC)', '(Close - Swing_Low_20) / Close', 'Jarak harga penutupan ke swing support terendah 20 candle terakhir.'),
        'Dist_Resistance': ('K2: Smart Money Concepts (SMC)', '(Swing_High_20 - Close) / Close', 'Jarak harga penutupan ke swing resistance tertinggi 20 candle terakhir.'),
        'BOS_Bull': ('K2: Smart Money Concepts (SMC)', 'I(Close > Swing_High_20)', 'Break of Structure Bullish: penutupan menembus atap resistensi 20 bar.'),
        'BOS_Bear': ('K2: Smart Money Concepts (SMC)', 'I(Close < Swing_Low_20)', 'Break of Structure Bearish: penutupan menembus lantai support 20 bar.'),
        'CHoCH_Bull': ('K2: Smart Money Concepts (SMC)', 'I(Close > Swing_High_20 and Trend_20 < 0)', 'Change of Character Bullish: pembalikan arah dari tren turun menjadi naik.'),
        'CHoCH_Bear': ('K2: Smart Money Concepts (SMC)', 'I(Close < Swing_Low_20 and Trend_20 > 0)', 'Change of Character Bearish: pembalikan arah dari tren naik menjadi turun.'),
        'Liquidity_Sweep_High': ('K2: Smart Money Concepts (SMC)', 'I(High > Swing_High_20 and Close < Swing_High_20)', 'Manipulasi likuiditas atas: ekor menembus resisten tetapi tutup di dalam.'),
        'Liquidity_Sweep_Low': ('K2: Smart Money Concepts (SMC)', 'I(Low < Swing_Low_20 and Close > Swing_Low_20)', 'Manipulasi likuiditas bawah: ekor menyapu stop loss ritel lalu memantul.'),
        'Order_Block_Bull': ('K2: Smart Money Concepts (SMC)', 'I(Bear_{t-2} and Impuls_{t})', 'Lilin bearish terakhir sebelum ledakan impulsif naik institusi.'),
        'Order_Block_Bear': ('K2: Smart Money Concepts (SMC)', 'I(Bull_{t-2} and Impuls_{t})', 'Lilin bullish terakhir sebelum ledakan impulsif turun institusi.'),
        'Fibo_Pos_100': ('K3: Fibonacci Spasial 100 Bar', '(Close - Min_100) / (Max_100 - Min_100 + 1e-6)', 'Posisi spasial harga relatif dalam rentang 100 candle (25 jam).'),
        'Fibo_Dist_382': ('K3: Fibonacci Spasial 100 Bar', '(Close - Fibo_38.2%) / Close', 'Jarak deviasi harga relatif terhadap rasio emas Fibonacci 38.2%.'),
        'Fibo_Dist_500': ('K3: Fibonacci Spasial 100 Bar', '(Close - Fibo_50.0%) / Close', 'Jarak deviasi harga relatif terhadap titik keseimbangan (Equilibrium 50%).'),
        'Fibo_Dist_618': ('K3: Fibonacci Spasial 100 Bar', '(Close - Fibo_61.8%) / Close', 'Jarak deviasi harga relatif terhadap Golden Pocket Fibonacci 61.8%.'),
        'RSI_14': ('K4: Osilator & Volatilitas M15', '100 - (100 / (1 + RS)) [14 Bar]', 'Relative Strength Index momentum 14 candle.'),
        'BB_Bandwidth': ('K4: Osilator & Volatilitas M15', '4 * Std_20 / (SMA_20 + 1e-9)', 'Lebar pita Bollinger Bands untuk mendeteksi kompresi/ekspansi volatilitas.'),
        'BB_Pos': ('K4: Osilator & Volatilitas M15', '(Close - Lower_BB) / (Upper_BB - Lower_BB + 1e-6)', 'Posisi harga penutupan di dalam rentang pita Bollinger Bands.'),
        'XAU_Return_1': ('K4: Osilator & Volatilitas M15', '(Close_t - Close_{t-1}) / Close_{t-1}', 'Laju pengembalian (return) harga emas 1 lilin (15 menit).'),
        'XAU_Return_3': ('K4: Osilator & Volatilitas M15', '(Close_t - Close_{t-3}) / Close_{t-3}', 'Laju pengembalian harga emas 3 lilin (45 menit).'),
        'XAU_Return_5': ('K4: Osilator & Volatilitas M15', '(Close_t - Close_{t-5}) / Close_{t-5}', 'Laju pengembalian harga emas 5 lilin (75 menit horizon).'),
        'Consecutive_Bull': ('K5: Tren & Dinamika Volume M15', 'Jumlah candle bullish beruntun', 'Runtunan lilin hijau berturut-turut yang menunjukkan ketahanan tren beli.'),
        'Consecutive_Bear': ('K5: Tren & Dinamika Volume M15', 'Jumlah candle bearish beruntun', 'Runtunan lilin merah berturut-turut yang menunjukkan agresi jual.'),
        'ATR_14': ('K5: Tren & Dinamika Volume M15', 'SMA_14(True_Range)', 'Average True Range mengukur volatilitas absolut harga dalam $ USD.'),
        'ADX_14': ('K5: Tren & Dinamika Volume M15', 'Average Directional Index 14 bar', 'Kekuatan tren harga: ADX > 25 menunjukkan tren terkonfirmasi kuat.'),
        'Volume_Ratio': ('K5: Tren & Dinamika Volume M15', 'Tick_Volume / SMA_20(Tick_Volume)', 'Rasio volume lilin saat ini dibanding rata-rata volume 20 lilin lampau.'),
        'Swing_High_20': ('K5: Tren & Dinamika Volume M15', 'max(High_{t-1} s/d High_{t-20})', 'Level harga tertinggi dalam 20 candle ke belakang (Resistensi Statis).'),
        'Zone_A_Bounce_Bull': ('K6: Integrasi Zona & Pantulan', 'I(Dist_Support <= 0.0015 and Lower_Wick >= 0.20)', 'Sinyal pantulan presisi tinggi di bibir support (jarak <= 0.15%).'),
        'Zone_A_Bounce_Bear': ('K6: Integrasi Zona & Pantulan', 'I(Dist_Resistance <= 0.0015 and Upper_Wick >= 0.20)', 'Sinyal penolakan presisi tinggi di bibir resistensi (jarak <= 0.15%).'),
        'Zone_B_Prox_Bull': ('K6: Integrasi Zona & Pantulan', 'I(Dist_Support <= 0.0040 and Lower_Wick >= 0.18)', 'Sinyal kedekatan zona support (jarak <= 0.40%) dengan ekor penolakan.'),
        'Zone_B_Prox_Bear': ('K6: Integrasi Zona & Pantulan', 'I(Dist_Resistance <= 0.0040 and Upper_Wick >= 0.18)', 'Sinyal kedekatan zona resisten (jarak <= 0.40%) dengan ekor penolakan.'),
        'Zone_Clearance_Safe_Bull': ('K6: Integrasi Zona & Pantulan', 'I(Dist_Resistance >= 0.0018)', 'Filter keamanan: ruang gerak ke resistensi lawan masih lega (>= 18 pip).'),
        'Zone_Clearance_Safe_Bear': ('K6: Integrasi Zona & Pantulan', 'I(Dist_Support >= 0.0018)', 'Filter keamanan: ruang gerak ke support lawan masih lega (>= 18 pip).'),
        'EMA_9_Cross_26_Bull': ('K7: Ribbon EMA 9/26 M15', 'I(EMA_9 > EMA_26)', 'Status tren jangka pendek M15: Golden Cross EMA 9 di atas EMA 26.'),
        'Dist_EMA9_M15': ('K7: Ribbon EMA 9/26 M15', '(Close - EMA_9) / Close', 'Jarak deviasi persentase harga penutupan ke garis cepat EMA 9.'),
        'Dist_EMA26_M15': ('K7: Ribbon EMA 9/26 M15', '(Close - EMA_26) / Close', 'Jarak deviasi persentase harga penutupan ke garis lambat EMA 26.'),
        'Spread_EMA_9_26': ('K7: Ribbon EMA 9/26 M15', '(EMA_9 - EMA_26) / Close', 'Lebar rentang antara EMA 9 dan EMA 26 mengukur akselerasi tren.'),
        'Pullback_EMA_Bull': ('K7: Ribbon EMA 9/26 M15', 'I(EMA_Bull and Low <= EMA_9 and Close > EMA_9 and Lower_Wick >= 0.20)', 'Pola pullback sehat: menyentuh EMA 9 lalu memantul kembali ke atas.'),
        'Pullback_EMA_Bear': ('K7: Ribbon EMA 9/26 M15', 'I(!EMA_Bull and High >= EMA_9 and Close < EMA_9 and Upper_Wick >= 0.20)', 'Pola pullback bearish: menyentuh EMA 9 lalu tertekan kembali ke bawah.'),
        'DXY_Return_1': ('K8: Transmisi DXY & SMT Divergence', '(DXY_t - DXY_{t-1}) / DXY_{t-1}', 'Laju pengembalian Indeks Dolar AS 1 lilin (15 menit).'),
        'DXY_Return_3': ('K8: Transmisi DXY & SMT Divergence', '(DXY_t - DXY_{t-3}) / DXY_{t-3}', 'Laju pengembalian Indeks Dolar AS 3 lilin (45 menit).'),
        'DXY_Trend': ('K8: Transmisi DXY & SMT Divergence', 'I(DXY > EMA_20(DXY))', 'Arah tren makro Dolar AS terhadap garis EMA 20.'),
        'XAU_DXY_Ratio_Return': ('K8: Transmisi DXY & SMT Divergence', 'XAU_Return_1 - DXY_Return_1', 'Spread divergensi diferensial laju gerak Emas terhadap Dolar AS.'),
        'DXY_Dist_Resistance': ('K8: Transmisi DXY & SMT Divergence', '(Swing_High_DXY - DXY) / DXY', 'Jarak DXY ke level resistensi puncak 20 lilin lampau.'),
        'DXY_Dist_Support': ('K8: Transmisi DXY & SMT Divergence', '(DXY - Swing_Low_DXY) / DXY', 'Jarak DXY ke level support lembah 20 lilin lampau.'),
        'DXY_At_Supply_POI': ('K8: Transmisi DXY & SMT Divergence', 'I(DXY_Dist_Resistance <= 0.0010)', 'Dolar berada di zona jenuh beli/supply POI (potensi memicu emas naik).'),
        'DXY_At_Demand_POI': ('K8: Transmisi DXY & SMT Divergence', 'I(DXY_Dist_Support <= 0.0010)', 'Dolar berada di zona jenuh jual/demand POI (potensi menekan emas turun).'),
        'DXY_RSI_14': ('K8: Transmisi DXY & SMT Divergence', 'RSI 14 bar pada instrumen DXY', 'Tingkat kejenuhan momentum Indeks Dolar AS.'),
        'DXY_BOS_Bull': ('K8: Transmisi DXY & SMT Divergence', 'I(DXY > Swing_High_DXY)', 'Konfirmasi DXY mencetak rekor tertinggi baru (breakout bullish).'),
        'DXY_BOS_Bear': ('K8: Transmisi DXY & SMT Divergence', 'I(DXY < Swing_Low_DXY)', 'Konfirmasi DXY mencetak rekor terendah baru (breakdown bearish).'),
        'SMT_Divergence_Bull': ('K8: Transmisi DXY & SMT Divergence', 'I(XAU_Sweep_Low == 1 and DXY_BOS_Bull == 0)', 'Manipulasi institusional: Emas sweep low tetapi Dolar gagal tembus puncak.'),
        'SMT_Divergence_Bear': ('K8: Transmisi DXY & SMT Divergence', 'I(XAU_Sweep_High == 1 and DXY_BOS_Bear == 0)', 'Manipulasi institusional: Emas sweep high tetapi Dolar gagal tembus lembah.'),
        'Trend_H1_Bull': ('K9: Konfluensi Multi-Timeframe H1 & H4', 'I(Close_H1 > EMA_50(H1))', 'Konfirmasi tren 1 Jam (H1): harga berada di atas EMA 50 H1.'),
        'Trend_H1_Strong': ('K9: Konfluensi Multi-Timeframe H1 & H4', 'I(|Close_H1 - EMA_50| / Close_H1 > 0.0030)', 'Kekuatan momentum tren H1 melampaui 0.30% jarak batas.'),
        'H1_Dist_EMA50': ('K9: Konfluensi Multi-Timeframe H1 & H4', '(Close_H1 - EMA_50) / Close_H1', 'Jarak kontinu persentase harga penutupan H1 ke garis tren EMA 50 H1.'),
        'Trend_H4_Bull': ('K9: Konfluensi Multi-Timeframe H1 & H4', 'I(Close_H4 > EMA_50(H4))', 'Konfirmasi tren 4 Jam (H4): arah tren besar institusional pasar.'),
        'Trend_H4_Strong': ('K9: Konfluensi Multi-Timeframe H1 & H4', 'I(|Close_H4 - EMA_50| / Close_H4 > 0.0050)', 'Kekuatan momentum tren H4 melampaui 0.50% jarak batas.'),
        'H4_Dist_EMA50': ('K9: Konfluensi Multi-Timeframe H1 & H4', '(Close_H4 - EMA_50) / Close_H4', 'Jarak kontinu persentase harga penutupan H4 ke garis tren EMA 50 H4.'),
        'Is_NFP_Week': ('K10: Kalender Makroekonomi Biner', 'I(Day <= 7 and DayName == "Friday")', 'Penanda hari rilis Non-Farm Payrolls (Jumat pekan pertama awal bulan).'),
        'Is_CPI_Day': ('K10: Kalender Makroekonomi Biner', 'I(Day in [10..15] and DayName == "Wednesday")', 'Penanda hari rilis inflasi AS (Consumer Price Index).'),
        'Is_FOMC_Week': ('K10: Kalender Makroekonomi Biner', 'I(Day in [15..22] and DayName == "Wednesday")', 'Penanda pekan pengumuman suku bunga acuan Federal Reserve (FOMC).')
    }

    for idx, f_name in enumerate(FEATURES_65, start=1):
        v1 = feats_c1[idx-1]
        v2 = feats_c2[idx-1]
        v3 = feats_c3[idx-1]
        grp, formula, desc = feature_meta_map.get(f_name, ("Kategori", "Formula", "Deskripsi"))
        
        row_vals = [idx, f_name, grp, v1, v2, v3, formula, desc]
        curr_r = idx + 2
        ws2.row_dimensions[curr_r].height = 20
        row_bg = fill_gray_light if idx % 2 == 0 else fill_zebra

        for c_idx, val in enumerate(row_vals, start=1):
            cell = ws2.cell(row=curr_r, column=c_idx, value=val)
            cell.font = font_cell
            cell.border = thin_border
            cell.fill = row_bg
            
            if c_idx == 1:
                cell.alignment = Alignment(horizontal='center', vertical='center')
            elif c_idx == 2:
                cell.font = font_code
                cell.alignment = Alignment(horizontal='left', vertical='center')
            elif c_idx in [4, 5, 6]:
                cell.alignment = Alignment(horizontal='right', vertical='center')
                if isinstance(val, float):
                    if val.is_integer():
                        cell.number_format = '0'
                    elif abs(val) >= 10:
                        cell.number_format = '#,##0.000'
                    else:
                        cell.number_format = '0.000000'
            elif c_idx == 7:
                cell.font = font_code
                cell.alignment = Alignment(horizontal='left', vertical='center')
            else:
                cell.alignment = Alignment(horizontal='left', vertical='center')

    for col in ws2.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws2.column_dimensions[col_letter].width = min(max(max_len + 3, 10), 65)

    # =========================================================================
    # TAB 3: NASKAH LENGKAP REVISI SEKSI 8 DENGAN 3 KASUS
    # =========================================================================
    ws3 = wb.create_sheet("Naskah_Revisi_Seksi_8")
    ws3.merge_cells('A1:F1')
    ws3['A1'] = "NASKAH REVISI RESMI SEKSI 8 PANDUAN PRESENTASI & ALUR KERJA MODEL SKRIPSI LIGHTGBM V5.2 (3 STUDI KASUS)"
    ws3['A1'].font = font_title
    ws3['A1'].fill = fill_navy
    ws3['A1'].alignment = Alignment(horizontal='center', vertical='center')
    ws3.row_dimensions[1].height = 28

    text_sections = [
        ("1. LATAR BELAKANG REVISI SEKSI 8", 
         "Pada versi draf sebelumnya, angka ilustrasi yang tercantum berada di harga lama ($2,650.00). Sesuai dengan data pengujian live forward testing terkini di broker Exness (15 Oktober 2026), harga emas XAUUSD sudah berada di rentang $4,150-an s/d $4,166-an USD.\nUntuk menunjukkan ketangguhan arsitektur Tiga Layer secara objektif dan ilmiah di hadapan Dosen Penguji, disajikan TIGA studi kasus empiris yang merefleksikan seluruh spektrum hasil trading:\n- Kasus 1: Model Berhasil & 75M Selaras (WIN +$8.50)\n- Kasus 2: Model Gagal 75M tetapi Tetap Profit via Layer C Trailing Lock (WIN +$4.50)\n- Kasus 3: Model Salah Prediksi & 75M Tidak Searah, Cut Loss Terkendali via Layer C Fixed SL (LOSS -$6.44)."),
        
        ("2. RINGKASAN METRIK KOMPARASI 3 STUDI KASUS",
         "Parameter Perbandingan | Kasus 1 (Trade #32) | Kasus 2 (Trade #37) | Kasus 3 (Trade #35)\n"
         "------------------------------------------------------------------------------------------------------------------------\n"
         "• Waktu Eksekusi WIB    : 15 Okt 2026, 20:15:00 WIB | 15 Okt 2026, 21:30:01 WIB | 15 Okt 2026, 21:00:00 WIB\n"
         "• Tiket Transaksi MT5   : Ticket #2694356172 | Ticket #2694963697 | Ticket #2694740843\n"
         "• Harga Penutupan Bar t : $4,157.469 (Bar 13:00 Server) | $4,156.796 (Bar 14:15 Server) | $4,154.739 (Bar 13:45 Server)\n"
         "• Harga Entry Pasar MT5 : $4,158.092 (BUY 0.01 Lot) | $4,157.388 (BUY 0.01 Lot) | $4,155.448 (BUY 0.01 Lot)\n"
         "• Skor Logit Mentah F(X): +0.5928 (400 Pohon) | +0.4263 (400 Pohon) | +0.6367 (400 Pohon)\n"
         "• Probabilitas P(BUY)   : 64.40% (Confidence 64.4%) | 60.50% (Confidence 60.5%) | 65.40% (Confidence 65.4% Sniper)\n"
         "• Keputusan Layer B     : LOLOS ENTRY (Conf >= 60%) | LOLOS ENTRY (Conf >= 60%) | LOLOS ENTRY (Conf >= 65%)\n"
         "• Harga Exit Riil MT5   : $4,166.590 (Hit TP Awal) | $4,161.890 (Hit Tier 3 Lock) | $4,149.010 (Hit Fixed Stop Loss)\n"
         "• Realized P/L ($)      : +$8.50 USD (WIN) | +$4.50 USD (WIN) | -$6.44 USD (LOSS)\n"
         "• Harga Close 75M (T+5) : $4,165.970 | $4,156.810 | $4,149.000\n"
         "• Validasi Prediksi 75M : BERHASIL (SELARAS 100%) | GAGAL (TIDAK SELARAS) | GAGAL (TIDAK SEARAH)\n"
         "• Evaluasi Sistem       : Kemenangan Sempurna AI | Penyelamatan Heroik Modal | Disiplin Cut-Loss Anti-Margin Call"),

        ("3. TEKS REVISI LENGKAP KASUS 1: PREDIKSI BERHASIL (75 MENIT SELARAS)",
         "Studi Kasus 1: Penutupan Lilin XAUUSD M15 pada Harga $4,157.47 (Trade #32 — 20:15 WIB)\n"
         "1. Kondisi Pasar (Tahap 1 & 2): Emas baru saja melakukan rejection kuat di area support dengan ekor bawah panjang (x2 = 0.5643) dan body ratio padat (x1 = 0.4113). Sistem mendeteksi Bullish Order Block (x14 = 1) di dekat batas support Zone B Prox (x34 = 1) dengan ruang gerak ke resistensi lawan masih sangat longgar (x36 = 1). Tren makro H1 dan H4 terkonfirmasi Bullish kuat di atas EMA 50 (x57 = 1, x60 = 1).\n"
         "2. Akumulasi 400 Pohon (Tahap 3a): Melalui class_weight='balanced' dan laju belajar eta = 0.02, kontribusi 400 pohon keputusan menghasilkan skor Logit mentah F(Xt) = +0.5928.\n"
         "3. Konversi Sigmoid (Tahap 3b): P(BUY) = 1 / (1 + e^-0.5928) = 1 / (1 + 0.5528) = 0.6440 (64.40%). Maka P(SELL) = 1 - 0.6440 = 0.3560 (35.60%).\n"
         "4. Keputusan Layer B & Eksekusi Layer C: Karena Confidence 64.40% >= 60.0% dan Spread 18 poin <= 35, order BUY 0.01 lot dieksekusi di harga $4,158.092. Dalam waktu 2 menit 20 detik, harga emas melonjak menyentuh Take Profit di $4,166.590 (+ $8.50 USD WIN).\n"
         "5. Validasi 75 Menit: Pada bar ke-5 (menit ke-75), harga penutupan emas berada di $4,165.970 (> Entry $4,158.092). Prediksi terbukti BERHASIL dan SELARAS 100%."),

        ("4. TEKS REVISI LENGKAP KASUS 2: GAGAL 75M TETAPI TETAP PROFIT (PROTEKSI LAYER C)",
         "Studi Kasus 2: Penutupan Lilin XAUUSD M15 pada Harga $4,156.80 (Trade #37 — 21:30 WIB)\n"
         "1. Kondisi Pasar (Tahap 1 & 2): Lilin M15 menunjukkan dorongan naik (x1 = 0.4753) dengan konfirmasi Bullish Order Block (x14 = 1) serta tren makro Bullish H1/H4 (x57 = 1, x60 = 1). Namun, terdapat resistensi tersembunyi yang ditandai oleh ekor atas sepanjang 30.1% (x3 = 0.3011).\n"
         "2. Akumulasi 400 Pohon (Tahap 3a): Akumulasi 400 pohon menghasilkan skor Logit yang lebih moderat, yaitu F(Xt) = +0.4263.\n"
         "3. Konversi Sigmoid (Tahap 3b): P(BUY) = 1 / (1 + e^-0.4263) = 1 / (1 + 0.6529) = 0.6050 (60.50%). Maka P(SELL) = 39.50%.\n"
         "4. Keputusan Layer B & Eksekusi Layer C: Confidence 60.50% lolos tipis di atas ambang batas 60.0%. Order BUY 0.01 lot masuk di harga $4,157.388 dengan target TP $4,165.890 dan SL $4,150.890.\n"
         "5. Dinamika Pasar & Penyelamatan Modal oleh Layer C: Pada menit ke-5 hingga ke-10, harga emas sempat menguat ke puncak $4,164.915 (+ $7.02 floating). Mesin Layer C seketika mengaktifkan Tier 3 Trailing Lock dan menaikkan SL ke $4,161.890. Saat pasar tiba-tiba berbalik arah turun tajam pada menit ke-12, posisi langsung tertutup otomatis di $4,161.890 dan MENGUNCI KEUNTUNGAN BERSIH + $4.50 USD.\n"
         "6. Evaluasi Kausal 75 Menit: Pada bar ke-5 (menit ke-75), pasar emas ternyata anjlok dan ditutup di harga $4,156.810 (< Entry $4,157.388). Secara horizon 75 menit, prediksi model GAGAL / TIDAK SELARAS. Namun modal tetap untung + $4.50 USD berkat Layer C."),

        ("5. TEKS REVISI LENGKAP KASUS 3: MODEL SALAH & TIDAK SEARAH (DISIPLIN STOP LOSS LAYER C)",
         "Studi Kasus 3: Penutupan Lilin XAUUSD M15 pada Harga $4,154.74 (Trade #35 — 21:00 WIB)\n"
         "1. Kondisi Pasar (Tahap 1 & 2): Lilin M15 menunjukkan indikasi rebound dengan body ratio 32% (x1 = 0.3202) dan momentum tren makro masih tercatat Bullish (x57 = 1, x60 = 1). Namun, pasar saat itu sedang mengalami saturasi likuiditas dengan ekor atas 38.4% (x3 = 0.3843).\n"
         "2. Akumulasi 400 Pohon (Tahap 3a): Evaluasi 400 pohon menghasilkan skor Logit F(Xt) = +0.6367.\n"
         "3. Konversi Sigmoid (Tahap 3b): P(BUY) = 1 / (1 + e^-0.6367) = 1 / (1 + 0.5290) = 0.6540 (65.40%). Model memicu sinyal kategori AI Sniper Buy (Confidence 65.40% >= 65.0%).\n"
         "4. Eksekusi Pasar & Dinamika Pembalikan (Layer C): Order BUY 0.01 lot masuk di harga $4,155.448 dengan Stop Loss ketat di $4,149.010 (-$6.50). Beberapa saat setelah posisi terbuka, lonjakan volume penjualan institusional tiba-tiba memicu pembalikan arah tajam (flash drop). Pada menit ke-10, harga emas menabrak batas Stop Loss di $4,149.010, dan posisi otomatis di-cut-loss dengan REALISASI LOSS: -$6.44 USD.\n"
         "5. Evaluasi Kausal 75 Menit: Pada menit ke-75, harga emas tetap tertekan di $4,149.000 (jauh di bawah entry $4,155.448). Prediksi model terbukti SALAH dan TIDAK SEARAH.\n"
         "6. Signifikansi Akademis Kasus 3: Kasus ini membuktikan dua hal penting di hadapan Penguji: (a) Kejujuran ilmiah bahwa model AI probabilistik tidak kebal terhadap anomali pasar sesaat, dan (b) Keberhasilan Layer C dalam menjalankan fungsi mitigasi risiko vital—membatasi kerugian tepat di -$6.44 USD dan melindungi modal akun dari kehancuran fatal (anti-margin call).")
    ]

    curr_row = 3
    for title, body in text_sections:
        ws3.cell(row=curr_row, column=1, value=title).font = font_sec
        ws3.row_dimensions[curr_row].height = 22
        curr_row += 1
        
        ws3.merge_cells(start_row=curr_row, start_column=1, end_row=curr_row+2, end_column=6)
        b_cell = ws3.cell(row=curr_row, column=1, value=body)
        b_cell.font = font_cell
        b_cell.alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
        b_cell.border = thin_border
        curr_row += 4

    ws3.column_dimensions['A'].width = 18
    ws3.column_dimensions['B'].width = 25
    ws3.column_dimensions['C'].width = 25
    ws3.column_dimensions['D'].width = 25
    ws3.column_dimensions['E'].width = 30
    ws3.column_dimensions['F'].width = 30

    # Simpan File Excel
    out_path_1 = r"d:\SKRIPSI INFORMATIKA\Revisi_Section8_Contoh_Hitungan_Nyata_65F.xlsx"
    out_path_2 = r"d:\SKRIPSI INFORMATIKA\03_DATA_DAN_HASIL_EVALUASI\Revisi_Section8_Contoh_Hitungan_Nyata_65F.xlsx"
    
    wb.save(out_path_1)
    wb.save(out_path_2)
    print(f"✅ Excel berhasil diperbarui:")
    print(f"1. {out_path_1}")
    print(f"2. {out_path_2}")

if __name__ == '__main__':
    build_excel_revisi()
