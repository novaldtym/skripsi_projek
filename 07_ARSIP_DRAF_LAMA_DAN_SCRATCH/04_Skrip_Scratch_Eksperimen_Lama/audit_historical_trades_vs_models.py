import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)
sys.path.append(os.path.join(BASE_DIR, "scratch"))

import numpy as np
import pandas as pd
import openpyxl
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

print("="*120)
print("🔍 AUDIT FORENSIK: UJI COBA MODEL LAMA VS MODEL BARU PADA RIWAYAT TRADE NYATA (EXCEL)")
print("="*120)

from audit_investigasi_lengkap_pro54_vs_skripsi65 import df, df_test, FEATS_77, FEATS_65
from test_pro_pattern_augmented import df_augmented, df_test_augmented, extract_chart_pattern_features
from test_pro_89_core_pattern import FEATS_89
from test_trader_zonal_triple_barrier import compute_3class_triple_barrier

# 1. Siapkan Model
print("🧠 1. Mempersiapkan & Melatih Model untuk Komparasi...")
train_df = df_augmented.iloc[:-5000].copy()
test_df  = df_test_augmented.copy()

# Target Lama: Binary T+5
y_train_binary = (train_df['close'].shift(-5) > train_df['close']).astype(int)
valid_b = ~train_df[FEATS_65].isna().any(axis=1) & ~y_train_binary.isna()

m_old_skripsi = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1
).fit(train_df[FEATS_65].values[valid_b], y_train_binary[valid_b])

# Target Baru: Triple-Barrier 3-Class (Horizon 5 lilin untuk Skripsi)
tb_skripsi_5b = compute_3class_triple_barrier(train_df, horizon=5, tp_val=8.50, sl_val=6.50)
m_new_skripsi = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1,
    objective='multiclass', num_class=3
).fit(train_df[FEATS_65].values, tb_skripsi_5b)

# Target Baru: Triple-Barrier 3-Class (Horizon 10 lilin untuk PRO 89F)
tb_pro_10b = compute_3class_triple_barrier(train_df, horizon=10, tp_val=8.50, sl_val=6.50)
m_new_pro_89 = LGBMClassifier(
    n_estimators=450, learning_rate=0.02, num_leaves=35,
    subsample=0.85, subsample_freq=1, colsample_bytree=0.85,
    class_weight='balanced', random_state=42, verbose=-1,
    objective='multiclass', num_class=3
).fit(train_df[FEATS_89].values, tb_pro_10b)

print("✅ Model selesai dilatih.")

# 2. Gabungkan Dataset Fitur Lengkap dengan Index Waktu
full_df = pd.concat([train_df, test_df])
print(f"Total dataset lilin M15 berfitur: {len(full_df)} (Mulai {full_df.index[0]} s/d {full_df.index[-1]})")

# 3. Baca Riwayat Transaksi Hari Ini dari Excel
def parse_excel_trades(excel_path, sheet_name):
    wb = openpyxl.load_workbook(excel_path, data_only=True)
    ws = wb[sheet_name]
    rows = list(ws.iter_rows(values_only=True))
    trades = []
    for r in rows[1:]:
        if r[0] is not None and str(r[0]).strip() != "":
            trades.append({
                'no': r[0],
                'ticket': r[1],
                'open_time': str(r[2]),
                'close_time': str(r[3]),
                'type': r[6],
                'lot': r[7],
                'entry': r[8],
                'sl': r[9],
                'tp': r[10],
                'exit': r[11],
                'pnl': r[13],
                'result': r[15]
            })
    return trades

trades_skripsi_today = parse_excel_trades(
    r"d:\SKRIPSI INFORMATIKA\Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx",
    "Trade Log Skripsi 65F (v5.2)"
)

trades_pro_today = parse_excel_trades(
    r"d:\SKRIPSI INFORMATIKA\Laporan_Forward_Testing_M15_PRO.xlsx",
    "Trade_History_PRO"
)

trades_skripsi_archive = parse_excel_trades(
    r"d:\SKRIPSI INFORMATIKA\Laporan_Forward_Testing_Model_Terbaru_SMC_Arsip_72_Trades_v42.xlsx",
    "Trade Log Pure 100 (v4.2)"
)

def evaluate_trade_on_models(trade_list, label_source):
    print("\n" + "="*125)
    print(f"📊 EVALUASI FORENSIK PER-TRANSAKSI: {label_source} (Total: {len(trade_list)} Transaksi)")
    print("="*125)
    print(f"{'No':<3} | {'Waktu Open':<19} | {'Tipe':<4} | {'Entry':<8} | {'PnL Aktual':<10} | {'Hasil Rill':<6} | {'Model Lama (Binary)':<20} | {'Skripsi Baru (3-Class)':<22} | {'PRO 89F Baru (3-Class)':<22}")
    print("-"*125)
    
    saved_losses_skripsi = 0
    saved_losses_pro = 0
    total_losses = 0
    
    for t in trade_list:
        ot = pd.to_datetime(t['open_time'])
        # Lilin tertutup yang memicu order adalah lilin sebelum/pada waktu open
        # Cari lilin M15 tertutup sebelum ot
        matched_idx = full_df.index[full_df.index <= ot]
        if len(matched_idx) == 0:
            print(f"{t['no']:<3} | {t['open_time']:<19} | {t['type']:<4} | {t['entry']:<8} | ${t['pnl']:<9.2f} | {t['result']:<6} | [DATA LILIN TIDAK DITEMUKAN]")
            continue
            
        bar_idx = matched_idx[-1]
        row_feats = full_df.loc[bar_idx]
        
        # 1. Prediksi Model Lama
        p_old = m_old_skripsi.predict_proba(row_feats[FEATS_65].values.reshape(1, -1))[0]
        prob_buy_old = p_old[1] * 100
        prob_sell_old = p_old[0] * 100
        if prob_buy_old >= 60.0: sig_old = f"BUY ({prob_buy_old:.1f}%)"
        elif prob_sell_old >= 60.0: sig_old = f"SELL ({prob_sell_old:.1f}%)"
        else: sig_old = f"STANDBY ({max(prob_buy_old, prob_sell_old):.1f}%)"
        
        # 2. Prediksi Skripsi Baru Triple-Barrier 3-Class
        p_sk_3c = m_new_skripsi.predict_proba(row_feats[FEATS_65].values.reshape(1, -1))[0]
        # p_sk_3c: [p_noise, p_buy, p_sell]
        p_noise_sk, p_buy_sk, p_sell_sk = p_sk_3c[0]*100, p_sk_3c[1]*100, p_sk_3c[2]*100
        if p_buy_sk >= 42.0 and p_buy_sk > p_sell_sk and p_buy_sk > p_noise_sk:
            sig_sk = f"BUY ({p_buy_sk:.1f}%)"
        elif p_sell_sk >= 42.0 and p_sell_sk > p_buy_sk and p_sell_sk > p_noise_sk:
            sig_sk = f"SELL ({p_sell_sk:.1f}%)"
        else:
            sig_sk = f"STANDBY (N:{p_noise_sk:.0f}%)"
            
        # 3. Prediksi PRO 89F Baru Triple-Barrier 3-Class
        p_pro_3c = m_new_pro_89.predict_proba(row_feats[FEATS_89].values.reshape(1, -1))[0]
        p_noise_pro, p_buy_pro, p_sell_pro = p_pro_3c[0]*100, p_pro_3c[1]*100, p_pro_3c[2]*100
        if p_buy_pro >= 42.0 and p_buy_pro > p_sell_pro and p_buy_pro > p_noise_pro:
            sig_pro = f"BUY ({p_buy_pro:.1f}%)"
        elif p_sell_pro >= 42.0 and p_sell_pro > p_buy_pro and p_sell_pro > p_noise_pro:
            sig_pro = f"SELL ({p_sell_pro:.1f}%)"
        else:
            sig_pro = f"STANDBY (N:{p_noise_pro:.0f}%)"
            
        is_loss = (t['result'] == 'LOSS') or (float(t['pnl']) < 0)
        if is_loss:
            total_losses += 1
            if "STANDBY" in sig_sk: saved_losses_skripsi += 1
            if "STANDBY" in sig_pro: saved_losses_pro += 1
            
        pnl_str = f"${float(t['pnl']):>6.2f}"
        print(f"{t['no']:<3} | {t['open_time']:<19} | {t['type']:<4} | {float(t['entry']):<8.2f} | {pnl_str:<10} | {t['result']:<6} | {sig_old:<20} | {sig_sk:<22} | {sig_pro:<22}")

    print("-"*125)
    print(f"📌 KESIMPULAN FORENSIK PADA TRANSAKSI LOSS:")
    print(f" • Total Transaksi LOSS Aktual: {total_losses}")
    print(f" • Transaksi LOSS yang BERHASIL DIHINDARI Skripsi Baru (STANDBY): {saved_losses_skripsi} dari {total_losses} ({saved_losses_skripsi/max(total_losses,1)*100:.1f}%)")
    print(f" • Transaksi LOSS yang BERHASIL DIHINDARI PRO 89F Baru (STANDBY):    {saved_losses_pro} dari {total_losses} ({saved_losses_pro/max(total_losses,1)*100:.1f}%)")
    print("="*125)

evaluate_trade_on_models(trades_skripsi_today, "TRANSAKSI HARI INI (SKRIPSI 65F)")
evaluate_trade_on_models(trades_pro_today, "TRANSAKSI HARI INI (PRO M15)")
evaluate_trade_on_models(trades_skripsi_archive[:25], "SAMPEL ARSIP 25 TRANSAKSI LALU (SKRIPSI v4.2)")
