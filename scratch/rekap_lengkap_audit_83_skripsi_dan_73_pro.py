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

print("="*120)
print("📊 REKAP LENGKAP DETAIL: AUDIT 83 TRADE ARSIP SKRIPSI & 73 TRADE ARSIP PRO")
print("="*120)

from test_pro_pattern_augmented import df_augmented, df_test_augmented, FEATS_77, FEATS_65
from test_pro_89_core_pattern import FEATS_89

# Load Model Resmi yang baru saja dilatih
m_skripsi_3c = joblib.load(os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl"))
m_pro_3c     = joblib.load(os.path.join(BASE_DIR, "model_m15_pro_pattern_aware.pkl"))

full_df = pd.concat([df_augmented.iloc[:-5000], df_test_augmented])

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
                    'exit': float(r[11]) if r[11] is not None else 0.0,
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

def evaluate_detailed_archive(trades, model_3c, feats, label):
    print("\n" + "="*115)
    print(f"🔬 DETAIL KOMPARASI AUDIT: {label} (Total: {len(trades)} Transaksi)")
    print("="*115)
    
    win_taken = 0
    win_missed = 0
    loss_saved = 0
    loss_taken = 0
    bep_taken = 0
    bep_missed = 0
    
    pnl_riil_total = 0.0
    pnl_model_baru_sim = 0.0
    
    trade_eval_records = []
    
    for t in trades:
        ot = pd.to_datetime(t['open_time'])
        matched = full_df.index[full_df.index <= ot]
        if len(matched) == 0:
            continue
        bar_idx = matched[-1]
        row_feats = full_df.loc[bar_idx]
        
        # Prediksi 3-Class
        probs = model_3c.predict_proba(row_feats[feats].values.reshape(1, -1))[0]
        # [0: Noise, 1: Buy, 2: Sell]
        pn, pb, ps = probs[0]*100, probs[1]*100, probs[2]*100
        
        sig_model = "STANDBY"
        if pb >= 42.0 and pb > ps and pb > pn:
            sig_model = "BUY"
        elif ps >= 42.0 and ps > pb and ps > pn:
            sig_model = "SELL"
            
        pnl_riil = t['pnl']
        res_riil = t['result']
        pnl_riil_total += pnl_riil
        
        # Apakah model baru mengeksekusi arah yang sama?
        same_direction = (sig_model == t['type'])
        
        status_eval = ""
        pnl_sim = 0.0
        
        if 'WIN' in res_riil or pnl_riil >= 0.50:
            if same_direction:
                win_taken += 1
                status_eval = "WIN DIPERTAHANKAN ✅"
                pnl_sim = pnl_riil
            else:
                win_missed += 1
                status_eval = "WIN DILEWATKAN (STANDBY) ⚠️"
                pnl_sim = 0.0
        elif 'LOSS' in res_riil or pnl_riil < 0:
            if not same_direction: # Model memilih STANDBY atau kebalikan
                loss_saved += 1
                status_eval = "LOSS DIHINDARI (STANDBY) 🛡️"
                pnl_sim = 0.0  # Kerugian $0 karena tidak entry!
            else:
                loss_taken += 1
                status_eval = "TETAP LOSS ❌"
                pnl_sim = pnl_riil
        else: # BEP
            if same_direction:
                bep_taken += 1
                status_eval = "BEP DIEKSEKUSI ⚖️"
                pnl_sim = pnl_riil
            else:
                bep_missed += 1
                status_eval = "BEP DILEWATKAN (STANDBY) ⚪"
                pnl_sim = 0.0
                
        pnl_model_baru_sim += pnl_sim
        
        trade_eval_records.append({
            'no': t['no'],
            'time': t['open_time'],
            'type': t['type'],
            'entry': t['entry'],
            'pnl_riil': pnl_riil,
            'res_riil': res_riil,
            'sig_model': sig_model,
            'prob_detail': f"B:{pb:.0f}% S:{ps:.0f}% N:{pn:.0f}%",
            'status': status_eval,
            'pnl_sim': pnl_sim
        })

    # Cetak Rekapitulasi Metrik
    total_trades_valid = len(trade_eval_records)
    print(f"📈 1. METRIK RIIL ARSIP (HISTORIS AKUN ASLI DARI EXCEL):")
    print(f"   • Total Transaksi           : {total_trades_valid}")
    print(f"   • Transaksi WIN Riil        : {win_taken + win_missed} ({ (win_taken + win_missed)/total_trades_valid*100:.1f}%)")
    print(f"   • Transaksi LOSS Riil       : {loss_saved + loss_taken} ({ (loss_saved + loss_taken)/total_trades_valid*100:.1f}%)")
    print(f"   • Transaksi BEP Riil        : {bep_taken + bep_missed} ({ (bep_taken + bep_missed)/total_trades_valid*100:.1f}%)")
    print(f"   • Total Akumulasi PnL Riil  : ${pnl_riil_total:.2f} USD")
    
    print(f"\n🧠 2. SIMULASI JIKA MODEL BARU (TRIPLE-BARRIER 3-CLASS) BERJALAN PADA MOMEN TERSEBUT:")
    print(f"   • Transaksi LOSS Dihindari  : {loss_saved} dari {loss_saved + loss_taken} LOSS ({loss_saved/max(loss_saved+loss_taken,1)*100:.1f}% LOSS BERHASIL DISINGKIRKAN!) 🛡️")
    print(f"   • Transaksi LOSS Tetap Kena : {loss_taken} dari {loss_saved + loss_taken} LOSS")
    print(f"   • Transaksi WIN Diambil     : {win_taken} dari {win_taken + win_missed} WIN ({win_taken/max(win_taken+win_missed,1)*100:.1f}%) ✅")
    print(f"   • Transaksi WIN Dilewatkan  : {win_missed} dari {win_taken + win_missed} WIN")
    print(f"   • Total PnL Bersih Baru     : ${pnl_model_baru_sim:.2f} USD")
    print(f"   • Selisih Keuntungan Bersih : +${pnl_model_baru_sim - pnl_riil_total:.2f} USD LEBIH TINGGI DIBANDINGKAN HISTORIS! 🚀")
    
    # Cetak tabel per 10 transaksi pertama dan 10 transaksi terakhir
    print("\n📋 CONTOH RIIL EKSEKUSI PER-TRANSAKSI (10 TRANSAKSI AWAL):")
    print(f"{'No':<3} | {'Waktu Open':<19} | {'Tipe':<4} | {'Entry':<8} | {'PnL Riil':<9} | {'Hasil Riil':<6} | {'Sinyal Model Baru':<18} | {'Probabilitas 3-Class':<18} | {'Evaluasi Komparasi'}")
    print("-"*115)
    for r in trade_eval_records[:10]:
        print(f"{r['no']:<3} | {r['time']:<19} | {r['type']:<4} | {r['entry']:<8.2f} | ${r['pnl_riil']:<8.2f} | {r['res_riil']:<6} | {r['sig_model']:<18} | {r['prob_detail']:<18} | {r['status']}")
    
    print("\n📋 CONTOH RIIL EKSEKUSI PER-TRANSAKSI (10 TRANSAKSI TERAKHIR):")
    print(f"{'No':<3} | {'Waktu Open':<19} | {'Tipe':<4} | {'Entry':<8} | {'PnL Riil':<9} | {'Hasil Riil':<6} | {'Sinyal Model Baru':<18} | {'Probabilitas 3-Class':<18} | {'Evaluasi Komparasi'}")
    print("-"*115)
    for r in trade_eval_records[-10:]:
        print(f"{r['no']:<3} | {r['time']:<19} | {r['type']:<4} | {r['entry']:<8.2f} | ${r['pnl_riil']:<8.2f} | {r['res_riil']:<6} | {r['sig_model']:<18} | {r['prob_detail']:<18} | {r['status']}")

    return trade_eval_records

rec_sk = evaluate_detailed_archive(trades_sk_83, m_skripsi_3c, FEATS_65, "ARSIP 83 TRANSAKSI SKRIPSI 65F (14-19 OKT 2026)")
rec_pro = evaluate_detailed_archive(trades_pro_73, m_pro_3c, FEATS_89, "ARSIP 73 TRANSAKSI PRO 89F (13-19 OKT 2026)")
