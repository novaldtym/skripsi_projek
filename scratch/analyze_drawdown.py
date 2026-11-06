import pandas as pd
import MetaTrader5 as mt5

df = pd.read_excel("Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx")

print("=== REKAP TRADE 50-64 ===")
for idx in range(50, len(df)):
    r = df.iloc[idx]
    print(f"Trade #{r['Trade Ke-']:2d} | Open: {r['Waktu Open']} | Close: {r['Waktu Close']} | {r['Tipe']:4s} @ {r['Harga Entry']:.3f} | SL: {r['Stop Loss (SL)']:.2f} | TP: {r['Take Profit (TP)']:.2f} | Exit: {r['Harga Exit']:.3f} | PnL: ${r['Profit ($ USD)']:+6.2f} | Saldo: ${r['Saldo ($ USD)']:.2f} | {r['Hasil']:4s} | {r['Keterangan / Alasan Exit']}")

print("\n=== RINGKASAN LOSS DI FASE DRAWDOWN (Trade 59 - 64) ===")
dd_trades = df.iloc[58:]
total_pnl = dd_trades['Profit ($ USD)'].sum()
wins = (dd_trades['Profit ($ USD)'] > 0).sum()
losses = (dd_trades['Profit ($ USD)'] < 0).sum()
print(f"Total Trade di Area Lingkaran Biru: {len(dd_trades)}")
print(f"Total PnL: ${total_pnl:+.2f}")
print(f"Win: {wins}, Loss: {losses}")
print(dd_trades[['Trade Ke-', 'Tipe', 'Harga Entry', 'Harga Exit', 'Profit ($ USD)', 'Hasil', 'Keterangan / Alasan Exit']])
