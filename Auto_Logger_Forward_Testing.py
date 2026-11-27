import sys
import os
import time
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import MetaTrader5 as mt5
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

try:
    if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if sys.stderr and hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

import tempfile
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_SCRATCH_TMP = os.path.join(BASE_DIR, "scratch", "tmp")
os.makedirs(_SCRATCH_TMP, exist_ok=True)
tempfile.tempdir = _SCRATCH_TMP
os.environ["TEMP"] = _SCRATCH_TMP
os.environ["TMP"] = _SCRATCH_TMP

# Path Excel Baru (Khusus Model Terbaru LightGBM SMC/ICT)
EXCEL_PATH_NEW_MODEL = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx") if os.path.exists(os.path.join(BASE_DIR, "Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx")) else r"d:\SKRIPSI INFORMATIKA\Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx"
EXCEL_PATH_M5        = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Model_M5_Scalping.xlsx") if os.path.exists(os.path.join(BASE_DIR, "Laporan_Forward_Testing_Model_M5_Scalping.xlsx")) else r"d:\SKRIPSI INFORMATIKA\Laporan_Forward_Testing_Model_M5_Scalping.xlsx"
EXCEL_PATH_ARCHIVE   = os.path.join(BASE_DIR, "Laporan_Forward_Testing_100_Trade.xlsx") if os.path.exists(os.path.join(BASE_DIR, "Laporan_Forward_Testing_100_Trade.xlsx")) else r"d:\SKRIPSI INFORMATIKA\Laporan_Forward_Testing_100_Trade.xlsx"
EXCEL_PATH_MASTER    = os.path.join(BASE_DIR, "MASTER_DATABASE_FORWARD_TESTING.xlsx") if os.path.exists(os.path.join(BASE_DIR, "MASTER_DATABASE_FORWARD_TESTING.xlsx")) else r"d:\SKRIPSI INFORMATIKA\MASTER_DATABASE_FORWARD_TESTING.xlsx"

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

# Magic ID Spesifik
MAGIC_PHASE_100  = 123242  # Magic ID Khusus: Pure 100 Trades Forward Testing (v4.2)
MAGIC_NEW_MODEL  = 123242  # Default aktif sekarang: v4.2 Pure 100
MAGIC_V41_ARCHIVE= 123230  # Arsip Batch 1 (v4.1 - 46 Trade)
MAGIC_M5_SCALP   = 123236  # Bot M5 Scalper

# CUTOFF WAKTU BATCH 4 RESMI (CLEAN RELOAD & RESET 22 OKTOBER 2026 19:40 WIB):
# 1. Versi 5.3 Skripsi 65 Fitur In-Model Intelligence (Reset Fresh Model Baru 29 Oktober 13:00 WIB):
SKRIPSI_V52_START_TIME = datetime(2026, 10, 29, 13, 0, 0)

# 2. Versi PRO V6.3 In-Model Intelligence Master: Dimulai 22 Oktober 2026 19:40:00 WIB
PRO_V62_START_TIME = datetime(2026, 10, 22, 19, 40, 0)

V52_START_TIME = SKRIPSI_V52_START_TIME
V42_START_TIME = SKRIPSI_V52_START_TIME
# 3. Versi 4.1 Batch 1 (Arsip 46 Trade): 18 September 2026 21:55:00 WIB
V37_START_TIME = datetime(2026, 9, 18, 21, 55, 0)
STARTING_BALANCE_DEFAULT = 500.00


def sync_mt5_trades_to_excel(
    excel_path=EXCEL_PATH_NEW_MODEL, 
    filter_new_model_only=True,
    magic_number=123242,
    comment_filter=None,
    model_label=None,
    sheet_title=None,
    summary_sheet_title=None,
    threshold_label=None,
    start_date=None,
    starting_balance=STARTING_BALANCE_DEFAULT,
    silent=False
):
    """
    Menyinkronkan data trade MT5 Versi 5.2 (Pure 100 Trades 65F & PRO 77F Master) ke tab khusus di Excel secara otomatis.
    - Menjaga tab arsip tetap utuh tanpa terhapus.
    - Menghitung perkembangan Saldo ($ USD) dari modal awal $500.00.
    - Menghitung Win Rate Murni (BEP dihitung Netral dan terpisah dari Win/Loss).
    """
    is_m5 = (magic_number in [123236, 123235]) or ("m5" in os.path.basename(excel_path).lower())
    is_v42 = (magic_number in [123242, 123243])
    is_pro = (magic_number in [155701, 155729, 155730, 155731]) or ("pro" in os.path.basename(excel_path).lower())

    if start_date is None:
        base_lower = os.path.basename(excel_path).lower()
        if "v27" in base_lower or "v28" in base_lower:
            start_date = datetime(2026, 11, 17, 22, 0, 0)
        elif "v25" in base_lower or "v26" in base_lower:
            start_date = datetime(2026, 11, 17, 22, 0, 0)
        elif "v23" in base_lower:
            start_date = datetime(2026, 11, 17, 22, 0, 0)
        elif "v21" in base_lower:
            start_date = datetime(2026, 11, 17, 22, 0, 0)
        elif "v19" in base_lower or "v20" in base_lower:
            start_date = datetime(2026, 11, 17, 22, 0, 0)
        elif "v17" in base_lower or "v18" in base_lower:
            start_date = datetime(2026, 11, 17, 22, 0, 0)
        elif "monolitik" in base_lower:
            start_date = datetime(2026, 11, 17, 22, 0, 0)
        elif is_pro:
            start_date = PRO_V62_START_TIME
        elif is_v42:
            start_date = SKRIPSI_V52_START_TIME
        else:
            start_date = V37_START_TIME

    if model_label is None:
        if is_m5:
            model_label = "LightGBM M5 v4.1 (Scalper Dynamic RRR)"
        elif is_v42:
            model_label = "LightGBM Kanonikal M15 (65 Fitur Balanced v5.2)"
        else:
            model_label = "LightGBM M15 v4.1 (Structural RRR + 30D HTF)"

    if threshold_label is None:
        if is_m5:
            threshold_label = "Versi 4.1 Multi-Zone Scalper (Dynamic RRR)"
        elif is_v42:
            threshold_label = "Versi 5.2 Pure AI 65F Balanced (Ambang 60% / 65% Sniper)"
        else:
            threshold_label = "Versi 4.1 (Structural RRR + Adaptive Hybrid)"

    # Tetapkan nama sheet khusus
    if sheet_title is None:
        if is_m5:
            sheet_title = "Trade Log M5 Scalping (v4.1)"
        elif is_v42:
            sheet_title = "Trade Log Skripsi 65F (v5.2)"
        else:
            sheet_title = "Trade Log Model Terbaru (v4.1)"

    if summary_sheet_title is None:
        if is_m5:
            summary_sheet_title = "Ringkasan Statistik M5 (v4.1)"
        elif is_v42:
            summary_sheet_title = "Ringkasan Statistik (v5.2)"
        else:
            summary_sheet_title = "Ringkasan Statistik (v4.1)"

    archive_log_name = "Trade Log M5 (Arsip v3.6)" if is_m5 else "Trade Log M15 (Arsip v3.6)"
    archive_stat_name = "Ringkasan Statistik (v3.6)"

    if not mt5.initialize(path=MT5_PATH):
        if not silent:
            print("⚠️ Gagal terhubung ke MT5 untuk sync history trade.")
        return None

    # Ambil history deal sejak cutoff Versi 3.6
    from_date = start_date - timedelta(hours=1)
    to_date = datetime.now() + timedelta(hours=1)
    deals = mt5.history_deals_get(from_date, to_date)
    
    trade_records = []

    if deals is not None and len(deals) > 0:
        # Kelompokkan deal berdasarkan position_id
        positions = {}
        for d in deals:
            pos_id = d.position_id
            if pos_id == 0:
                continue
                
            if pos_id not in positions:
                positions[pos_id] = {'in': None, 'out': None}
                
            if d.entry == 0:  # DEAL_ENTRY_IN (Open)
                positions[pos_id]['in'] = d
            elif d.entry in [1, 2]:  # DEAL_ENTRY_OUT (Close)
                positions[pos_id]['out'] = d

        for pos_id, p in positions.items():
            deal_in = p['in']
            deal_out = p['out']
            
            if deal_in is not None and deal_out is not None:
                deal_time = datetime.fromtimestamp(deal_in.time)
                # Filter deal HANYA yang dibuka SETELAH cutoff Versi 3.6
                if deal_time < start_date:
                    continue

                # Filter khusus model/magic
                if filter_new_model_only:
                    base_lower_f = os.path.basename(excel_path).lower()
                    if is_v42:
                        if int(magic_number) == 123243:
                            allowed_magics = [123243]
                        else:
                            allowed_magics = [123242] if any(k in base_lower_f for k in ["v25", "v27", "v19"]) else [123242, 123230]
                        if deal_in.magic not in allowed_magics:
                            continue
                    elif deal_in.magic != magic_number:
                        continue
                    if comment_filter is not None and comment_filter.lower() not in (deal_in.comment or '').lower():
                        continue

                # Isolasi Ketat PRO V20 (Ref 20) vs PRO V21 (Ref 21) (Magic 155701):
                # - PRO V20 (Ref 20): Kanonikal 8 Trade (5 Nov 07:15 s/d 5 Nov 18:16:03 WIB, Saldo $537.92, 6W/2L, WR 75.0%).
                # - PRO V21 (Ref 21): Trade sejak 5 Nov 22:00 WIB ke atas (dimulai dari tiket 2806860352).
                base_lower = os.path.basename(excel_path).lower()
                if "v20" in base_lower:
                    if deal_time < datetime(2026, 11, 5, 0, 0) or deal_time > datetime(2026, 11, 5, 19, 0):
                        continue
                elif "v21" in base_lower:
                    if deal_time < datetime(2026, 11, 5, 22, 0):
                        continue

                open_time_dt = datetime.fromtimestamp(deal_in.time)
                close_time_dt = datetime.fromtimestamp(deal_out.time)
                open_time = open_time_dt.strftime('%Y-%m-%d %H:%M:%S')
                close_time = close_time_dt.strftime('%Y-%m-%d %H:%M:%S')
                
                # Durasi Trade
                dur_seconds = int((close_time_dt - open_time_dt).total_seconds())
                hours = dur_seconds // 3600
                mins = (dur_seconds % 3600) // 60
                secs = dur_seconds % 60
                dur_str = f"{hours}j {mins}m" if hours > 0 else f"{mins}m {secs}d"
                
                symbol = deal_in.symbol
                trade_type = "BUY" if deal_in.type == 0 else "SELL"
                lot_size = deal_in.volume
                open_price = deal_in.price
                close_price = deal_out.price
                profit = deal_out.profit + deal_out.swap + deal_out.commission
                
                # Ambil detail SL dan TP dari order history
                orders = mt5.history_orders_get(position=pos_id)
                sl_price = 0.0
                tp_price = 0.0
                if orders:
                    for o in orders:
                        if o.sl > 0: sl_price = o.sl
                        if o.tp > 0: tp_price = o.tp
                
                # Alasan penutupan
                cmt_low = (deal_out.comment or '').lower()
                if "[tp" in cmt_low:
                    close_reason = "Hit Take Profit (TP)"
                elif "[sl" in cmt_low:
                    if profit > 0:
                        close_reason = "Trailing Lock (BEP +$0.20)"
                    else:
                        close_reason = "Hit Stop Loss (SL)"
                elif "scalp tp" in cmt_low:
                    close_reason = "Bot Dynamic Scalp TP"
                elif "trailing" in cmt_low:
                    close_reason = "Bot Trailing Profit Lock"
                elif "cut-loss" in cmt_low or "invalidation" in cmt_low or "reversal" in cmt_low:
                    close_reason = "AI Early Cut-Loss (Reversal)"
                elif "be" in cmt_low:
                    close_reason = "Hit Break-Even"
                else:
                    close_reason = deal_out.comment if deal_out.comment else "Bot Market Close"

                if trade_type == "BUY":
                    pips = (close_price - open_price) * 10.0
                else:
                    pips = (open_price - close_price) * 10.0

                # Klasifikasi status baru: BEP zone ($0.00 < profit <= $0.50) dianggap BEP, bukan WIN murni
                # BEP_PENDING akan diproses lebih lanjut oleh Scenario_Evaluator_Engine (evaluasi candle 75m)
                BEP_MAX_PROFIT = 0.50
                BEP_MIN_LOSS   = -0.50
                is_bep_exit = any(x in cmt_low for x in ['break-even', ' be', 'bep', 'trailing'])
                if profit > BEP_MAX_PROFIT:
                    status = "WIN"
                elif profit < BEP_MIN_LOSS:
                    status = "LOSS"
                elif profit == 0.0:
                    status = "BEP"
                else:
                    # Profit tipis dalam BEP zone — akan dievaluasi ulang oleh Scenario Evaluator
                    status = "BEP"

                # Transparansi & Kejujuran Penuh: Semua transaksi MT5 dicatat apa adanya tanpa penyembunyian filter
                trade_records.append({
                    'Ticket Posisi': pos_id,
                    'Waktu Open': open_time,
                    'Waktu Close': close_time,
                    'Durasi': dur_str,
                    'Simbol': symbol,
                    'Tipe': trade_type,
                    'Lot': lot_size,
                    'Harga Entry': open_price,
                    'Stop Loss (SL)': sl_price,
                    'Take Profit (TP)': tp_price,
                    'Harga Exit': close_price,
                    'Pips (P/L)': round(pips, 1),
                    'Profit ($ USD)': round(profit, 2),
                    'Hasil': status,
                    'Keterangan / Alasan Exit': close_reason,
                    'Model AI': model_label
                })

    # Jangan shutdown MT5 di sini agar koneksi bot/server tetap stabil
    # mt5.shutdown()

    # Evaluasi mendalam otomatis setiap trade tertutup ke Scenario Evaluator Engine
    eval_lookup = {}
    csv_eval_file = os.path.join(BASE_DIR, "Evaluasi_Skenario_Trade.csv")
    if os.path.exists(csv_eval_file):
        try:
            df_eval_pre = pd.read_csv(csv_eval_file)
            for _, erow in df_eval_pre.iterrows():
                eval_lookup[str(erow.get('Ticket Posisi')).strip()] = erow
        except Exception:
            pass

    if (is_v42 or is_pro) and len(trade_records) > 0:
        try:
            import Scenario_Evaluator_Engine as scenario_eval
            has_new_eval = False
            for tr_rec in trade_records:
                res = scenario_eval.evaluate_and_record_trade(tr_rec, sync_excel=False)
                if res is not None:
                    has_new_eval = True
                    tr_rec['Close 75m ($)'] = res.get('Close Candle 75m ($)')
                    tr_rec['Validasi Model 75M'] = res.get('Validasi Model 75M', 'MENUNGGU')
                else:
                    t_str = str(tr_rec.get('Ticket Posisi')).strip()
                    if t_str in eval_lookup:
                        erow = eval_lookup[t_str]
                        tr_rec['Close 75m ($)'] = erow.get('Close Candle 75m ($)')
                        tr_rec['Validasi Model 75M'] = erow.get('Validasi Model 75M', 'MENUNGGU')
            if has_new_eval:
                scenario_eval.sync_scenario_evaluation_to_excel()
        except Exception:
            pass

    for tr_rec in trade_records:
        if 'Close 75m ($)' not in tr_rec or pd.isna(tr_rec.get('Close 75m ($)')):
            t_str = str(tr_rec.get('Ticket Posisi')).strip()
            if t_str in eval_lookup:
                tr_rec['Close 75m ($)'] = eval_lookup[t_str].get('Close Candle 75m ($)')
                tr_rec['Validasi Model 75M'] = eval_lookup[t_str].get('Validasi Model 75M', 'MENUNGGU')
            else:
                tr_rec['Close 75m ($)'] = None
                tr_rec['Validasi Model 75M'] = 'MENUNGGU'

    # Hitung saldo kumulatif dan metrik
    headers = [
        'Trade Ke-', 'Ticket Posisi', 'Waktu Open', 'Waktu Close', 'Durasi',
        'Simbol', 'Tipe', 'Lot', 'Harga Entry', 'Stop Loss (SL)', 'Take Profit (TP)',
        'Harga Exit', 'Pips (P/L)', 'Profit ($ USD)', 'Saldo ($ USD)', 'Hasil',
        'Close 75m ($)', 'Validasi Model 75M', 'Keterangan / Alasan Exit', 'Model AI'
    ]

    running_balance = starting_balance
    if len(trade_records) > 0:
        df_trades = pd.DataFrame(trade_records)
        df_trades.sort_values(by='Waktu Close', ascending=True, inplace=True)
        df_trades.reset_index(drop=True, inplace=True)
        df_trades.insert(0, 'Trade Ke-', df_trades.index + 1)
        
        # Tambahkan kolom Saldo ($ USD)
        saldo_list = []
        for pnl in df_trades['Profit ($ USD)']:
            running_balance += pnl
            saldo_list.append(round(running_balance, 2))
        
        # Sisipkan sebelum kolom 'Hasil'
        insert_idx = df_trades.columns.get_loc('Hasil')
        df_trades.insert(insert_idx, 'Saldo ($ USD)', saldo_list)

        total_trades = len(df_trades)
        wins = len(df_trades[df_trades['Profit ($ USD)'] > 0.25])
        beps = len(df_trades[(df_trades['Profit ($ USD)'] >= 0.0) & (df_trades['Profit ($ USD)'] <= 0.25)])
        losses = len(df_trades[df_trades['Profit ($ USD)'] < 0.0])
        # Win Rate Murni: Win / (Win + Loss), BEP dihitung NETRAL
        decided_trades = wins + losses
        win_rate = (wins / decided_trades) * 100.0 if decided_trades > 0 else 0.0
        total_pnl = df_trades['Profit ($ USD)'].sum()
        roi = (total_pnl / starting_balance) * 100.0
        
        total_win_dollars = df_trades[df_trades['Profit ($ USD)'] > 0]['Profit ($ USD)'].sum()
        total_loss_dollars = abs(df_trades[df_trades['Profit ($ USD)'] < 0]['Profit ($ USD)'].sum())
        profit_factor = (total_win_dollars / total_loss_dollars) if total_loss_dollars > 0 else (total_win_dollars if total_win_dollars > 0 else 1.0)
        avg_profit = total_pnl / total_trades if total_trades > 0 else 0.0
        pf_str = f"{profit_factor:.2f}" if total_loss_dollars > 0 else ("Maksimal (100% Win, 0 Loss)" if wins > 0 else "-")
    else:
        df_trades = pd.DataFrame(columns=headers)
        total_trades = 0
        wins = 0
        beps = 0
        losses = 0
        win_rate = 0.0
        total_pnl = 0.0
        roi = 0.0
        avg_profit = 0.0
        pf_str = "-"

    summary_df = pd.DataFrame([
        {'Metrik Evaluasi Forward Testing': 'Nama Model', 'Nilai Evaluasi': f"{model_label} (28 Fitur SMC/ICT + DXY + MTF)"},
        {'Metrik Evaluasi Forward Testing': 'Metode Eksekusi', 'Nilai Evaluasi': 'Otomatis 0-Delay (MetaTrader 5 API)'},
        {'Metrik Evaluasi Forward Testing': 'Ambang Batas Keyakinan (Threshold)', 'Nilai Evaluasi': threshold_label},
        {'Metrik Evaluasi Forward Testing': 'Target Forward Testing Skripsi', 'Nilai Evaluasi': '100 Trade'},
        {'Metrik Evaluasi Forward Testing': 'Saldo Awal Evaluasi', 'Nilai Evaluasi': f"${starting_balance:.2f} USD"},
        {'Metrik Evaluasi Forward Testing': 'Saldo Terkini', 'Nilai Evaluasi': f"${running_balance:.2f} USD"},
        {'Metrik Evaluasi Forward Testing': 'Total Trade Otomatis Selesai', 'Nilai Evaluasi': f"{total_trades} Trade"},
        {'Metrik Evaluasi Forward Testing': 'Progres Evaluasi (%)', 'Nilai Evaluasi': f"{(total_trades / 100.0) * 100:.1f}%"},
        {'Metrik Evaluasi Forward Testing': 'Jumlah Trade WIN (Murni)', 'Nilai Evaluasi': f"{wins} Trade"},
        {'Metrik Evaluasi Forward Testing': 'Jumlah Trade BEP (Netral)', 'Nilai Evaluasi': f"{beps} Trade"},
        {'Metrik Evaluasi Forward Testing': 'Jumlah Trade LOSS (Rugi)', 'Nilai Evaluasi': f"{losses} Trade"},
        {'Metrik Evaluasi Forward Testing': 'Win Rate Murni (%) [Win/(Win+Loss)]', 'Nilai Evaluasi': f"{win_rate:.2f}%"},
        {'Metrik Evaluasi Forward Testing': 'Win Rate Total (%) [Win/Total]', 'Nilai Evaluasi': f"{(wins / total_trades * 100.0) if total_trades > 0 else 0.0:.2f}%"},
        {'Metrik Evaluasi Forward Testing': 'Total Akumulasi Profit ($ USD)', 'Nilai Evaluasi': f"${total_pnl:+.2f} USD"},
        {'Metrik Evaluasi Forward Testing': 'Return on Investment (ROI)', 'Nilai Evaluasi': f"{roi:+.2f}%"},
        {'Metrik Evaluasi Forward Testing': 'Rata-rata Profit per Trade', 'Nilai Evaluasi': f"${avg_profit:+.2f} USD"},
        {'Metrik Evaluasi Forward Testing': 'Profit Factor', 'Nilai Evaluasi': pf_str},
        {'Metrik Evaluasi Forward Testing': 'Waktu Pembaruan Terakhir', 'Nilai Evaluasi': datetime.now().strftime('%Y-%m-%d %H:%M:%S WIB')}
    ])

    temp_excel_path = f"{excel_path}.tmp_{os.getpid()}_{int(time.time()*1000)}.xlsx"
    try:
        if not os.path.exists(excel_path):
            wb = openpyxl.Workbook()
            wb.remove(wb.active)
        else:
            wb = None
            last_load_err = None
            for _ in range(3):
                try:
                    wb = openpyxl.load_workbook(excel_path)
                    break
                except Exception as load_err:
                    last_load_err = load_err
                    time.sleep(0.08)
            if wb is None:
                if not silent:
                    print(f"⚠️ Warning: load_workbook gagal ({last_load_err}), membuat workbook baru bersih...")
                wb = openpyxl.Workbook()
                wb.remove(wb.active)

        # 1. Pastikan tab arsip v3.5 dinamai dengan benar dan aman
        old_default_log = "Trade Log M5 Scalping" if is_m5 else "Trade Log Model Terbaru"
        if old_default_log in wb.sheetnames and archive_log_name not in wb.sheetnames:
            wb[old_default_log].title = archive_log_name
        if "Ringkasan Statistik" in wb.sheetnames and archive_stat_name not in wb.sheetnames:
            wb["Ringkasan Statistik"].title = archive_stat_name

        # 2. Kelola Sheet Log v3.6
        if sheet_title in wb.sheetnames:
            ws_log = wb[sheet_title]
            ws_log.delete_rows(1, ws_log.max_row + 1)
        else:
            ws_log = wb.create_sheet(title=sheet_title, index=0)

        # 3. Kelola Sheet Statistik v3.6
        if summary_sheet_title in wb.sheetnames:
            ws_stat = wb[summary_sheet_title]
            ws_stat.delete_rows(1, ws_stat.max_row + 1)
        else:
            ws_stat = wb.create_sheet(title=summary_sheet_title, index=1)

        # Styling
        header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        win_fill         = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
        loss_fill        = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
        bep_rebound_fill = PatternFill(start_color="DBEAFE", end_color="DBEAFE", fill_type="solid")  # biru muda
        bep_netral_fill  = PatternFill(start_color="F3F4F6", end_color="F3F4F6", fill_type="solid")  # abu-abu
        thin_border = Border(
            left=Side(style='thin', color='D9D9D9'),
            right=Side(style='thin', color='D9D9D9'),
            top=Side(style='thin', color='D9D9D9'),
            bottom=Side(style='thin', color='D9D9D9')
        )

        # Isi Header Log
        for col_idx, col_name in enumerate(headers, 1):
            c = ws_log.cell(row=1, column=col_idx, value=col_name)
            c.fill = header_fill
            c.font = header_font
            c.alignment = Alignment(horizontal="center", vertical="center")

        # Isi Data Log
        for r_idx, row in df_trades.iterrows():
            row_num = r_idx + 2
            status_val = str(row.get('Hasil', ''))
            if status_val == "WIN":
                row_fill = win_fill
            elif status_val == "LOSS":
                row_fill = loss_fill
            elif status_val == "BEP_REBOUND":
                row_fill = bep_rebound_fill
            elif status_val == "BEP_NETRAL":
                row_fill = bep_netral_fill
            else:
                row_fill = None
            
            for c_idx, col_name in enumerate(headers, 1):
                val = row.get(col_name, '')
                cell = ws_log.cell(row=row_num, column=c_idx, value=val)
                cell.border = thin_border
                if row_fill:
                    cell.fill = row_fill
                if c_idx in [1, 2, 5, 6, 7, 13, 15, 16]:
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                elif c_idx in [8, 9, 10, 11, 12, 14, 15]:
                    cell.alignment = Alignment(horizontal="right", vertical="center")

        # Auto width Log
        for col in ws_log.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = get_column_letter(col[0].column)
            ws_log.column_dimensions[col_letter].width = max(max_len + 4, 13)

        # Isi Data Summary
        c1_head = ws_stat.cell(row=1, column=1, value="Metrik Evaluasi Forward Testing")
        c2_head = ws_stat.cell(row=1, column=2, value="Nilai Evaluasi")
        for c in [c1_head, c2_head]:
            c.fill = header_fill
            c.font = header_font
            c.alignment = Alignment(horizontal="center", vertical="center")
            c.border = thin_border

        for r_idx, (_, r_data) in enumerate(summary_df.iterrows(), 2):
            c1 = ws_stat.cell(row=r_idx, column=1, value=r_data['Metrik Evaluasi Forward Testing'])
            c2 = ws_stat.cell(row=r_idx, column=2, value=r_data['Nilai Evaluasi'])
            c1.border = thin_border
            c2.border = thin_border
            c1.font = Font(name="Calibri", size=11, bold=True)
            c2.alignment = Alignment(horizontal="left", vertical="center")

        # Auto width Summary
        for col in ws_stat.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = get_column_letter(col[0].column)
            ws_stat.column_dimensions[col_letter].width = max(max_len + 4, 25)

        # Jadikan tab Log v3.6 sebagai active sheet dan simpan secara atomik
        wb.active = ws_log
        wb.save(temp_excel_path)
        for _ in range(6):
            try:
                os.replace(temp_excel_path, excel_path)
                break
            except PermissionError:
                time.sleep(0.08)
        if not silent:
            print(f"✅ Rekap Forward Testing Versi 3.6 Berhasil Disinkronkan ke:")
            print(f"   📁 {excel_path} [Tab: {sheet_title}]")

        # Sinkronkan otomatis ke MASTER_DATABASE_FORWARD_TESTING.xlsx jika ada trade baru
        try:
            target_tab = (
                "PRO_V31_67F_LIVE" if magic_number == 155731 else (
                "PRO_V30_117F_LIVE" if magic_number == 155730 else (
                "PRO_V29_LABA_LIVE" if magic_number == 155729 else "PRO_73F_CHAMPION_LIVE"))
            ) if is_pro else (
                "SKRIPSI_V31_67F_LIVE" if magic_number == 123243 else ("SKRIPSI_65F_LIVE_AKTIF" if is_v42 else None)
            )
            if target_tab and os.path.exists(EXCEL_PATH_MASTER) and df_trades is not None and len(df_trades) > 0:
                _sync_tab_to_master_database(df_trades, target_tab)
        except Exception:
            pass
    except Exception as e:
        if not silent:
            print(f"⚠️ Catatan Sync Excel ({os.path.basename(excel_path)}): {e}")
    finally:
        if os.path.exists(temp_excel_path):
            try:
                os.remove(temp_excel_path)
            except Exception:
                pass

    return summary_df, df_trades


def _sync_tab_to_master_database(df_trades, target_tab):
    """Menyinkronkan data trade model aktif secara atomik ke tab terkait di MASTER_DATABASE_FORWARD_TESTING.xlsx
    serta memastikan setiap transaksi tercatat di tab master REKAP_GLOBAL_SEMUA_TRADE untuk visualisasi Wide Mode.
    """
    if not os.path.exists(EXCEL_PATH_MASTER) or df_trades is None or df_trades.empty:
        return
    temp_path = EXCEL_PATH_MASTER + f".tmp_{os.getpid()}_{int(time.time()*1000)}"
    try:
        wb_m = openpyxl.load_workbook(EXCEL_PATH_MASTER)

        # 1. Tulis ke tab model spesifik (SKRIPSI_65F_LIVE_AKTIF atau PRO_73F_CHAMPION_LIVE)
        if target_tab in wb_m.sheetnames:
            ws = wb_m[target_tab]
            headers = [ws.cell(row=1, column=c).value for c in range(1, ws.max_column + 1)]
            if ws.max_row > 1:
                ws.delete_rows(2, ws.max_row)
            for r_idx, (_, row) in enumerate(df_trades.iterrows(), 2):
                for c_idx, h in enumerate(headers, 1):
                    val = row.get(h, None)
                    ws.cell(row=r_idx, column=c_idx, value=val)

        # 2. Sinkronkan tiket baru ke REKAP_GLOBAL_SEMUA_TRADE (Dataset Master & Wide Mode)
        if "REKAP_GLOBAL_SEMUA_TRADE" in wb_m.sheetnames:
            ws_global = wb_m["REKAP_GLOBAL_SEMUA_TRADE"]
            existing_tickets = set()
            max_no = 0
            for r in range(2, ws_global.max_row + 1):
                no_val = ws_global.cell(row=r, column=1).value
                ticket_val = ws_global.cell(row=r, column=5).value
                if no_val is not None:
                    try:
                        max_no = max(max_no, int(no_val))
                    except Exception:
                        pass
                if ticket_val is not None:
                    try:
                        existing_tickets.add(int(ticket_val))
                    except Exception:
                        existing_tickets.add(str(ticket_val).strip())

            is_pro = "PRO" in target_tab
            is_v31_pro = ("PRO_V31" in target_tab)
            is_v31_sk = ("SKRIPSI_V31" in target_tab)
            is_v30 = "V30" in target_tab
            is_v29 = "V29" in target_tab
            ref_model = "REF-31-PRO" if is_v31_pro else ("REF-31-SKRIPSI" if is_v31_sk else ("REF-30" if is_v30 else ("REF-29" if is_v29 else ("REF-MDL-12" if is_pro else "REF-MDL-11"))))
            nama_model = "PRO V31 Dual Binary 67F" if is_v31_pro else ("Skripsi V31 3-Class 67F" if is_v31_sk else ("PRO V30 117F Binary" if is_v30 else ("PRO V29 Laba 113F Binary" if is_v29 else ("PRO 73F Geometric Master" if is_pro else "Skripsi 65F Kanonikal"))))
            magic_num = 155731 if is_v31_pro else (123243 if is_v31_sk else (155730 if is_v30 else (155729 if is_v29 else (155701 if is_pro else 123242))))

            for _, r_val in df_trades.iterrows():
                t_posisi = r_val.get('Ticket Posisi')
                try:
                    t_pos_int = int(t_posisi)
                except Exception:
                    t_pos_int = t_posisi

                if t_pos_int not in existing_tickets and str(t_posisi).strip() not in existing_tickets:
                    max_no += 1
                    next_row = ws_global.max_row + 1
                    pnl = float(r_val.get('Profit ($ USD)', 0.0) or 0.0)
                    hasil = str(r_val.get('Hasil', 'WIN' if pnl >= 0 else 'LOSS'))
                    alasan = str(r_val.get('Keterangan / Alasan Exit', ''))
                    komentar = f"[{'tp' if 'Take Profit' in alasan else 'sl'} {r_val.get('Harga Exit', 0)}]"

                    row_data = [
                        max_no,
                        ref_model,
                        nama_model,
                        magic_num,
                        t_pos_int,
                        t_pos_int,
                        str(r_val.get('Waktu Open', '')),
                        str(r_val.get('Waktu Close', '')),
                        str(r_val.get('Tipe', 'BUY')),
                        float(r_val.get('Lot', 0.01)),
                        float(r_val.get('Harga Entry', 0.0)),
                        float(r_val.get('Harga Exit', 0.0)),
                        pnl,
                        0,
                        pnl,
                        hasil,
                        alasan,
                        komentar
                    ]
                    for c_idx, val in enumerate(row_data, 1):
                        ws_global.cell(row=next_row, column=c_idx, value=val)
                    existing_tickets.add(t_pos_int)

        # 3. Update tab KOMPARASI_STATISTIK_MODEL jika tersedia
        if "KOMPARASI_STATISTIK_MODEL" in wb_m.sheetnames and "REKAP_GLOBAL_SEMUA_TRADE" in wb_m.sheetnames:
            ws_komp = wb_m["KOMPARASI_STATISTIK_MODEL"]
            glob_rows = ws_global.max_row - 1
            glob_wins = 0
            glob_pnl = 0.0
            for r in range(2, ws_global.max_row + 1):
                st = str(ws_global.cell(row=r, column=16).value or '').upper()
                p = ws_global.cell(row=r, column=15).value
                if st == 'WIN': glob_wins += 1
                try: glob_pnl += float(p or 0.0)
                except Exception: pass
            glob_loss = glob_rows - glob_wins
            glob_wr = (glob_wins / glob_rows * 100.0) if glob_rows > 0 else 0.0

            ws_komp.cell(row=2, column=2, value=f"{glob_rows} Trade")
            ws_komp.cell(row=2, column=3, value=f"{glob_wins} Trade")
            ws_komp.cell(row=2, column=4, value=f"{glob_loss} Trade")
            ws_komp.cell(row=2, column=5, value=f"{glob_wr:.1f}%")
            ws_komp.cell(row=2, column=6, value=f"${glob_pnl:+.2f}")

            if target_tab in wb_m.sheetnames:
                ws_spec = wb_m[target_tab]
                spec_rows = max(0, ws_spec.max_row - 1)
                spec_wins = 0
                spec_pnl = 0.0
                for r in range(2, ws_spec.max_row + 1):
                    # Cari kolom 'Hasil' dan 'Profit ($ USD)'
                    st = ''
                    p = 0.0
                    for c in range(1, ws_spec.max_column + 1):
                        h_val = ws_spec.cell(row=1, column=c).value
                        if h_val == 'Hasil':
                            st = str(ws_spec.cell(row=r, column=c).value or '').upper()
                        elif h_val == 'Profit ($ USD)':
                            p = ws_spec.cell(row=r, column=c).value
                    if st == 'WIN': spec_wins += 1
                    try: spec_pnl += float(p or 0.0)
                    except Exception: pass
                spec_loss = spec_rows - spec_wins
                spec_wr = (spec_wins / spec_rows * 100.0) if spec_rows > 0 else 0.0

                komp_target_row = 3 if "SKRIPSI" in target_tab else 4
                ws_komp.cell(row=komp_target_row, column=2, value=f"{spec_rows} Trade")
                ws_komp.cell(row=komp_target_row, column=3, value=f"{spec_wins} Trade")
                ws_komp.cell(row=komp_target_row, column=4, value=f"{spec_loss} Trade")
                ws_komp.cell(row=komp_target_row, column=5, value=f"{spec_wr:.1f}%")
                ws_komp.cell(row=komp_target_row, column=6, value=f"${spec_pnl:+.2f}")

        wb_m.save(temp_path)
        for _ in range(5):
            try:
                os.replace(temp_path, EXCEL_PATH_MASTER)
                break
            except PermissionError:
                time.sleep(0.1)
    except Exception as ex:
        print(f"⚠️ Error sinkronisasi Master Database: {ex}")
    finally:
        if os.path.exists(temp_path):
            try: os.remove(temp_path)
            except Exception: pass


if __name__ == "__main__":
    print("Memperbarui Excel M15...")
    sync_mt5_trades_to_excel(
        excel_path=EXCEL_PATH_NEW_MODEL,
        filter_new_model_only=True,
        magic_number=MAGIC_NEW_MODEL,
        model_label="LightGBM M15 v3.7 (Wide SL + RRR 2.5 + Sniper)"
    )
