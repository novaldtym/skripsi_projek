"""
=============================================================================
AUDIT HISTORIS MENDALAM: 80+ TRADE ARSIP & TRADE LIVE DASHBOARD (SKRIPSI & PRO)
=============================================================================
Tujuan:
1. Menguji model baru (100% In-Model Intelligence, TP $8.50 / SL $6.50, Thresh 58%)
   pada seluruh riwayat trade:
   a. 83 Trade Arsip Skripsi (19 Okt 2026)
   b. 73 Trade Arsip PRO (19 Okt 2026)
   c. 18 Trade Live Skripsi (21-22 Okt 2026 - seperti di screenshot user)
   d. 11 Trade Live PRO (21-22 Okt 2026 - seperti di screenshot user)
2. Menghitung secara nyata:
   - Berapa trade loss lama yang berhasil dicegah/dihindari?
   - Berapa trade yang berhasil dimenangkan?
   - Apakah sistem benar-benar stabil dan profitabel di masa lalu maupun saat ini?
=============================================================================
"""

import os, sys, warnings
import pandas as pd, numpy as np
import openpyxl

warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

from test_pure_in_model_zero_filter import clf, FEATURES_65, df_clean

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

def load_excel_trades(file_path):
    if not os.path.exists(file_path):
        print(f"File tidak ditemukan: {file_path}")
        return []
    wb = openpyxl.load_workbook(file_path, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    trades = []
    # Deteksi header
    header = [str(c).strip().lower() if c is not None else "" for c in rows[0]]
    
    # Cari indeks kolom penting
    idx_no = 0
    idx_open = -1
    idx_type = -1
    idx_entry = -1
    idx_profit = -1
    idx_res = -1
    
    for c_i, h in enumerate(header):
        if "waktu open" in h or "open time" in h or (h == "waktu"):
            if idx_open == -1: idx_open = c_i
        elif "tipe" in h or "type" in h or "arah" in h:
            if idx_type == -1: idx_type = c_i
        elif "harga entry" in h or h == "entry":
            if idx_entry == -1: idx_entry = c_i
        elif ("profit" in h or "pnl" in h) and "take" not in h and "tp" not in h:
            if idx_profit == -1: idx_profit = c_i
        elif "hasil" in h or "result" in h:
            if idx_res == -1: idx_res = c_i
            
    for r in rows[1:]:
        if r[0] is None or str(r[0]).strip() == "": continue
        try:
            trades.append({
                'no': r[0],
                'open_time': str(r[idx_open]),
                'type': str(r[idx_type]).upper().strip(),
                'entry': float(r[idx_entry]),
                'pnl': float(r[idx_profit]),
                'res': str(r[idx_res]).upper().strip()
            })
        except Exception:
            pass
    return trades

# 1. Load File-file
f_skripsi_arsip = os.path.join(BASE_DIR, r"04_ARSIP_MODEL_DAN_NOTEBOOK\Arsip_Forward_Testing_81Trades_19Okt2026\Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx")
f_pro_arsip     = os.path.join(BASE_DIR, r"04_ARSIP_MODEL_DAN_NOTEBOOK\Arsip_Forward_Testing_81Trades_19Okt2026\Laporan_Forward_Testing_M15_PRO.xlsx")
f_skripsi_live  = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx")
f_pro_live      = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO.xlsx")

trades_sk_arsip = load_excel_trades(f_skripsi_arsip)
trades_pro_arsip = load_excel_trades(f_pro_arsip)
trades_sk_live  = load_excel_trades(f_skripsi_live)
trades_pro_live = load_excel_trades(f_pro_live)

c_vals = df_clean['close']
h_vals = df_clean['high']
l_vals = df_clean['low']

TP_PTS = 8.50
SL_PTS = 6.50
THRESH = 0.58 # 58%

def evaluate_historical_list(trade_list, dataset_name):
    print("\n" + "="*115)
    print(f"🔬 PENGUJIAN MODEL BARU PADA: {dataset_name} ({len(trade_list)} Transaksi)")
    print("="*115)
    
    old_pnl = sum(t['pnl'] for t in trade_list)
    old_w = sum(1 for t in trade_list if "WIN" in t['res'])
    old_l = sum(1 for t in trade_list if "LOSS" in t['res'])
    old_b = sum(1 for t in trade_list if "BEP" in t['res'])
    
    new_pnl = 0.0
    new_w = 0
    new_l = 0
    new_standby = 0
    avoided_loss_count = 0
    converted_to_win = 0
    
    for t in trade_list:
        try:
            ot = pd.to_datetime(t['open_time'])
        except Exception:
            continue
            
        matching_idx = df_clean.index[df_clean.index <= ot]
        if len(matching_idx) == 0:
            continue
        c_time = matching_idx[-1]
        
        # Ekstrak fitur model baru
        feat_row = df_clean.loc[c_time, FEATURES_65].values.reshape(1, -1)
        p = clf.predict_proba(feat_row)[0]
        pn, pb, ps = p[0], p[1], p[2]
        
        sig = None
        if pb >= THRESH and pb > ps and pb > pn: sig = 'BUY'
        elif ps >= THRESH and ps > pb and ps > pn: sig = 'SELL'
        
        if sig is None:
            new_standby += 1
            if "LOSS" in t['res']:
                avoided_loss_count += 1
            continue
            
        # Jika model baru entry: jalankan simulasi TP $8.50 / SL $6.50
        loc_i = df_clean.index.get_loc(c_time)
        entry_p = c_vals.iloc[loc_i]
        trade_res = None
        trade_pnl = 0.0
        
        for s in range(1, 49):
            if loc_i + s >= len(df_clean): break
            hi = h_vals.iloc[loc_i + s]
            li = l_vals.iloc[loc_i + s]
            
            if sig == 'BUY':
                if li <= entry_p - SL_PTS:
                    trade_res = 'LOSS'; trade_pnl = -SL_PTS - 0.35; break
                if hi >= entry_p + TP_PTS:
                    trade_res = 'WIN'; trade_pnl = TP_PTS - 0.35; break
            else:
                if hi >= entry_p + SL_PTS:
                    trade_res = 'LOSS'; trade_pnl = -SL_PTS - 0.35; break
                if li <= entry_p - TP_PTS:
                    trade_res = 'WIN'; trade_pnl = TP_PTS - 0.35; break
                    
        if trade_res == 'WIN':
            new_w += 1
            new_pnl += trade_pnl
            if "LOSS" in t['res']:
                converted_to_win += 1
        elif trade_res == 'LOSS':
            new_l += 1
            new_pnl += trade_pnl
            
    print(f"{'Metrik Komparasi':<35} | {'Bot Lama Riil':<20} | {'Model Baru (In-Model AI)':<25}")
    print("-" * 85)
    print(f"{'Total Transaksi':<35} | {len(trade_list):<20} | {new_w + new_l} Entry ({new_standby} Standby)")
    print(f"{'Win / Loss':<35} | {f'{old_w}W / {old_l}L / {old_b}BEP':<20} | {f'{new_w} WIN / {new_l} LOSS':<25}")
    old_wr = round(old_w / len(trade_list) * 100, 1) if len(trade_list) > 0 else 0
    new_tot = (new_w + new_l)
    new_wr = round(new_w / new_tot * 100, 1) if new_tot > 0 else 0
    print(f"{'Win Rate':<35} | {old_wr:>5.1f}%{'':<14} | {new_wr:>5.1f}%")
    print(f"{'Net PnL Total':<35} | ${old_pnl:>+8.2f} USD{'':<7} | ${new_pnl:>+8.2f} USD")
    print(f"{'Trade LOSS Lama Terselamatkan':<35} | -{'':<19} | {avoided_loss_count} LOSS Terhindar + {converted_to_win} Menjadi WIN")
    print("="*115)

evaluate_historical_list(trades_sk_arsip, "83 TRADE ARSIP SKRIPSI (v5.2)")
evaluate_historical_list(trades_pro_arsip, "73 TRADE ARSIP PRO (v6.0)")
evaluate_historical_list(trades_sk_live, "18 TRADE LIVE DASHBOARD SKRIPSI (Screenshot User)")
evaluate_historical_list(trades_pro_live, "11 TRADE LIVE DASHBOARD PRO (Screenshot User)")
