import urllib.request, json
import pandas as pd

url = 'http://192.168.0.169:5000/api/trades'
resp = urllib.request.urlopen(url, timeout=5)
trades = json.loads(resp.read().decode('utf-8'))

df = pd.DataFrame(trades)
df['time_in'] = pd.to_datetime(df['time_in'])
df['time_out'] = pd.to_datetime(df['time_out'])
df = df.sort_values('time_in').reset_index(drop=True)

print("=== URUTAN KRONOLOGIS TRANSAKSI HARI INI (18 NOV 2026) ===")
for idx, r in df.iterrows():
    model_tag = "PRO" if "PRO" in r['model'] else "SKRIPSI"
    dur = (r['time_out'] - r['time_in']).total_seconds() / 60
    print(f"#{idx+1} [{model_tag}] Ticket {r['ticket']} | {r['type']} @ {r['open_price']:.2f} -> {r['close_price']:.2f} | PnL: {r['profit']:+.2f} USD ({r['status']}) | In: {r['time_in'].strftime('%H:%M')} Out: {r['time_out'].strftime('%H:%M')} ({dur:.0f}m) | Alasan: {r['alasan']}")
