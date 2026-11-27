import requests

base = "http://192.168.0.169:5000"

print("1. Testing /api/status...")
r_status = requests.get(f"{base}/api/status", timeout=5)
print("Status code:", r_status.status_code, "Bots:", r_status.json().get('bots'))

print("\n2. Testing /api/summary...")
r_sum = requests.get(f"{base}/api/summary", timeout=5)
s = r_sum.json()
print(f"PRO Bal: {s.get('pro_current_balance')}, Trades: {s.get('pro_trades')}, Wins: {s.get('pro_wins')}, Losses: {s.get('pro_losses')}, BEPs: {s.get('pro_beps')}, WR: {s.get('pro_win_rate')}%, Net PnL: ${s.get('pro_net_profit')}")

print("\n3. Testing /api/models/registry...")
r_reg = requests.get(f"{base}/api/models/registry", timeout=5)
reg = r_reg.json()
for m in reg.get('models', []):
    if m.get('id') == 'PRO-79F-V23':
        print(f"Registry PRO: Trades={m.get('total_trades')}, Bal={m.get('current_balance')}, W/B/L={m.get('wins')}/{m.get('beps')}/{m.get('losses')}, WR={m.get('win_rate')}%")

print("\n4. Testing /api/portfolio/journey?bot_filter=pro_only...")
r_j = requests.get(f"{base}/api/portfolio/journey?bot_filter=pro_only", timeout=5)
j = r_j.json()
print("Journey PRO Summary:", j.get('summary'))
print(f"Journey Curve Points: {len(j.get('curve', []))}")
for p in j.get('curve', []):
    print(f"  #{p.get('index')}: {p.get('date')} | PnL: {p.get('pnl')} | Bal: {p.get('balance')} | Growth: {p.get('growth_pct')}%")

print("\n5. Testing /api/models/trades/PRO-79F-V23...")
r_t = requests.get(f"{base}/api/models/trades/PRO-79F-V23", timeout=5)
trades = r_t.json()
print(f"Total trades: {len(trades)}")
for t in trades:
    print(f"  #{t.get('Ticket Posisi')}: {t.get('Tipe')} | Profit: ${t.get('Profit ($ USD)')} | Saldo: ${t.get('Saldo ($ USD)')} | Hasil: {t.get('Hasil')} | Reason: {t.get('Keterangan / Alasan Exit')}")

