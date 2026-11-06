import urllib.request, json

req = urllib.request.urlopen('http://127.0.0.1:5000/api/models/registry')
data = json.loads(req.read().decode('utf-8'))

print(f"{'No':<3} | {'ID':<25} | {'Short Name':<32} | {'Trades':<6} | {'Balance':<10} | {'Status'}")
print("-" * 95)
for i, m in enumerate(data.get('models', []), 1):
    mid = m.get('id', '')
    short = m.get('short_name', '')
    trades = m.get('total_trades', 0)
    bal = f"${m.get('current_balance', 500.0):.2f}"
    act = []
    if m.get('is_active_skripsi'): act.append('ACTIVE SKRIPSI')
    if m.get('is_active_pro'): act.append('ACTIVE PRO')
    status = ", ".join(act) if act else "STANDBY"
    print(f"{i:<3} | {mid:<25} | {short:<32} | {trades:<6} | {bal:<10} | {status}")

