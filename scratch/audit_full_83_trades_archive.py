import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)
sys.path.append(os.path.join(BASE_DIR, "scratch"))

import joblib
import numpy as np
import pandas as pd
import openpyxl
from lightgbm import LGBMClassifier

print("="*125)
print("🔍 AUDIT KOMPREHENSIF SELURUH ARSIP FORWARD TESTING (83 TRADES SKRIPSI & 73 TRADES PRO)")
print("="*125)

from audit_investigasi_lengkap_pro54_vs_skripsi65 import df, df_test, FEATS_77, FEATS_65
from test_pro_pattern_augmented import df_augmented, df_test_augmented
from test_pro_89_core_pattern import FEATS_89
from test_trader_zonal_triple_barrier import compute_3class_triple_barrier

# 1. Load Model Asli yang Disimpan di Disk
actual_skripsi_pkl = os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl")
actual_pro_pkl     = os.path.join(BASE_DIR, "model_m15_pro_77_features.pkl")

print(f"📦 Memuat Model Asli Disk: {actual_skripsi_pkl}...")
m_actual_skripsi = joblib.load(actual_skripsi_pkl)
print(f"📦 Memuat Model Asli Disk: {actual_pro_pkl}...")
m_actual_pro = joblib.load(actual_pro_pkl)

# 2. Latih Model Baru Triple-Barrier 3-Class
train_df = df_augmented.iloc[:-5000].copy()
test_df  = df_test_augmented.copy()
full_df  = pd.concat([train_df, test_df])

print("🧠 Melatih Model Skripsi 65F Triple-Barrier 3-Class (Horizon 5 Lilin)...")
tb_skripsi_5b = compute_3class_triple_barrier(train_df, horizon=5, tp_val=8.50, sl_val=6.50)
m_new_skripsi = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1,
    objective='multiclass', num_class=3
).fit(train_df[FEATS_65].values, tb_skripsi_5b)

print("🧠 Melatih Model PRO 89F Triple-Barrier 3-Class (Horizon 10 Lilin)...")
tb_pro_10b = compute_3class_triple_barrier(train_df, horizon=10, tp_val=8.50, sl_val=6.50)
m_new_pro_89 = LGBMClassifier(
    n_estimators=450, learning_rate=0.02, num_leaves=35,
    subsample=0.85, subsample_freq=1, colsample_bytree=0.85,
    class_weight='balanced', random_state=42, verbose=-1,
    objective='multiclass', num_class=3
).fit(train_df[FEATS_89].values, tb_pro_10b)

# 3. Fungsi Parse Excel
def parse_excel_sheet(path, sheet_name):
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[sheet_name]
    rows = list(ws.iter_rows(values_only=True))
    trades = []
    for r in rows[1:]:
        if r[0] is not None and str(r[0]).strip() != "":
            try:
                trades.append({
                    'no': int(r[0]),
                    'open_time': str(r[2]),
                    'type': str(r[6]).upper().strip(),
                    'entry': float(r[8]),
                    'pnl': float(r[13]),
                    'result': str(r[15]).upper().strip()
                })
            except Exception:
                pass
    return trades

trades_sk_83 = parse_excel_sheet(
    os.path.join(BASE_DIR, r"04_ARSIP_MODEL_DAN_NOTEBOOK\Arsip_Forward_Testing_81Trades_19Okt2026\Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx"),
    "Trade Log Skripsi 65F (v5.2)"
)

trades_pro_73 = parse_excel_sheet(
    os.path.join(BASE_DIR, r"04_ARSIP_MODEL_DAN_NOTEBOOK\Arsip_Forward_Testing_81Trades_19Okt2026\Laporan_Forward_Testing_M15_PRO.xlsx"),
    "Trade_History_PRO"
)

def run_archive_audit(trade_list, model_old, feats_old, is_pro=False, label=""):
    print("\n" + "="*125)
    print(f"📊 REKAP AUDIT PENUH: {label} (Total: {len(trade_list)} Transaksi)")
    print("="*125)
    
    total_loss_actual = 0
    total_win_actual  = 0
    total_bep_actual  = 0
    
    saved_loss_new_sk = 0
    saved_loss_new_pro = 0
    kept_win_new_sk = 0
    kept_win_new_pro = 0
    
    pnl_actual_sum = sum(t['pnl'] for t in trade_list)
    
    # Detail per trade
    loss_details = []
    
    for t in trade_list:
        ot = pd.to_datetime(t['open_time'])
        matched_idx = full_df.index[full_df.index <= ot]
        if len(matched_idx) == 0:
            continue
        bar_idx = matched_idx[-1]
        row_feats = full_df.loc[bar_idx]
        
        # Prediksi Model Lama Asli Disk
        p_old = model_old.predict_proba(row_feats[feats_old].values.reshape(1, -1))[0]
        prob_buy_old = p_old[1] * 100
        prob_sell_old = p_old[0] * 100
        if prob_buy_old >= 60.0: sig_old = f"BUY ({prob_buy_old:.1f}%)"
        elif prob_sell_old >= 60.0: sig_old = f"SELL ({prob_sell_old:.1f}%)"
        else: sig_old = f"STANDBY ({max(prob_buy_old, prob_sell_old):.1f}%)"
        
        # Prediksi Skripsi Baru (3-Class)
        p_sk = m_new_skripsi.predict_proba(row_feats[FEATS_65].values.reshape(1, -1))[0]
        # [noise, buy, sell]
        p_n_sk, p_b_sk, p_s_sk = p_sk[0]*100, p_sk[1]*100, p_sk[2]*100
        if p_b_sk >= 42.0 and p_b_sk > p_s_sk and p_b_sk > p_n_sk: sig_sk = f"BUY ({p_b_sk:.1f}%)"
        elif p_s_sk >= 42.0 and p_s_sk > p_b_sk and p_s_sk > p_n_sk: sig_sk = f"SELL ({p_s_sk:.1f}%)"
        else: sig_sk = f"STANDBY (N:{p_n_sk:.0f}%)"
        
        # Prediksi PRO 89F Baru (3-Class)
        p_pr = m_new_pro_89.predict_proba(row_feats[FEATS_89].values.reshape(1, -1))[0]
        p_n_pr, p_b_pr, p_s_pr = p_pr[0]*100, p_pr[1]*100, p_pr[2]*100
        if p_b_pr >= 42.0 and p_b_pr > p_s_pr and p_b_pr > p_n_pr: sig_pro = f"BUY ({p_b_pr:.1f}%)"
        elif p_s_pr >= 42.0 and p_s_pr > p_b_pr and p_s_pr > p_n_pr: sig_pro = f"SELL ({p_s_pr:.1f}%)"
        else: sig_pro = f"STANDBY (N:{p_n_pr:.0f}%)"
        
        res = t['result']
        if 'LOSS' in res or t['pnl'] < 0:
            total_loss_actual += 1
            is_saved_sk = ("STANDBY" in sig_sk)
            is_saved_pro = ("STANDBY" in sig_pro)
            if is_saved_sk: saved_loss_new_sk += 1
            if is_saved_pro: saved_loss_new_pro += 1
            loss_details.append({
                'no': t['no'], 'time': t['open_time'], 'type': t['type'], 'entry': t['entry'],
                'pnl': t['pnl'], 'sig_old': sig_old, 'sig_sk': sig_sk, 'sig_pro': sig_pro,
                'saved_sk': is_saved_sk, 'saved_pro': is_saved_pro
            })
        elif 'WIN' in res or t['pnl'] > 0.5:
            total_win_actual += 1
            if ("BUY" in sig_sk and t['type'] == "BUY") or ("SELL" in sig_sk and t['type'] == "SELL"):
                kept_win_new_sk += 1
            if ("BUY" in sig_pro and t['type'] == "BUY") or ("SELL" in sig_pro and t['type'] == "SELL"):
                kept_win_new_pro += 1
        else:
            total_bep_actual += 1

    print(f"📈 METRIK RIIL ARSIP:")
    print(f" • Total Transaksi: {len(trade_list)}")
    print(f" • Akumulasi PnL Riil: ${pnl_actual_sum:.2f}")
    print(f" • Komposisi: {total_win_actual} WIN | {total_loss_actual} LOSS | {total_bep_actual} BEP")
    print(f"\n🛡️ PERLINDUNGAN TERHADAP TRANSAKSI LOSS OLEH MODEL BARU:")
    print(f" • Transaksi LOSS yang BERHASIL DIHINDARI Skripsi 3-Class (STANDBY): {saved_loss_new_sk} / {total_loss_actual} ({saved_loss_new_sk/max(total_loss_actual,1)*100:.1f}%)")
    print(f" • Transaksi LOSS yang BERHASIL DIHINDARI PRO 89F 3-Class (STANDBY):    {saved_loss_new_pro} / {total_loss_actual} ({saved_loss_new_pro/max(total_loss_actual,1)*100:.1f}%)")
    
    print(f"\n📋 SAMPEL 10 TRANSAKSI LOSS & PERILAKU MODEL BARU:")
    print(f"{'No':<3} | {'Waktu Open':<19} | {'Tipe':<4} | {'Entry':<8} | {'PnL':<8} | {'Model Lama Disk':<18} | {'Skripsi Baru 3-Class':<22} | {'PRO 89F 3-Class':<22}")
    print("-"*125)
    for ld in loss_details[:10]:
        print(f"{ld['no']:<3} | {ld['time']:<19} | {ld['type']:<4} | {ld['entry']:<8.2f} | ${ld['pnl']:<7.2f} | {ld['sig_old']:<18} | {ld['sig_sk']:<22} | {ld['sig_pro']:<22}")
    print("="*125)

run_archive_audit(trades_sk_83, m_actual_skripsi, FEATS_65, is_pro=False, label="ARSIP SKRIPSI 83 TRANSAKSI (14-19 OKT 2026)")
run_archive_audit(trades_pro_73, m_actual_pro, FEATS_77, is_pro=True, label="ARSIP PRO 73 TRANSAKSI (13-19 OKT 2026)")
