import urllib.request, json

# 1. Summary
req = urllib.request.urlopen('http://127.0.0.1:5000/api/summary')
summary = json.loads(req.read().decode('utf-8'))
print('SUMMARY:')
print('  Balance Skripsi:', summary.get('summary', {}).get('current_balance'))
print('  Net PnL Skripsi:', summary.get('summary', {}).get('net_profit_usd'))
print('  Win Rate Skripsi:', summary.get('summary', {}).get('win_rate'))
print('  Total Trades Skripsi:', summary.get('summary', {}).get('total_trades'))
print('  Active Model Skripsi:', summary.get('summary', {}).get('active_model_name'))

# 2. PRO Summary
req_pro = urllib.request.urlopen('http://127.0.0.1:5000/api/summary?bot_filter=pro')
sum_pro = json.loads(req_pro.read().decode('utf-8'))
print('\nPRO SUMMARY:')
print('  Balance PRO:', sum_pro.get('summary', {}).get('current_balance'))
print('  Net PnL PRO:', sum_pro.get('summary', {}).get('net_profit_usd'))
print('  Win Rate PRO:', sum_pro.get('summary', {}).get('win_rate'))
print('  Total Trades PRO:', sum_pro.get('summary', {}).get('total_trades'))
print('  Active Model PRO:', sum_pro.get('summary', {}).get('active_pro_model_name'))

# 3. Models Registry
req_reg = urllib.request.urlopen('http://127.0.0.1:5000/api/models/registry')
reg = json.loads(req_reg.read().decode('utf-8'))
print('\nMODELS REGISTRY (First 6):')
for m in reg.get('models', [])[:6]:
    mid = m.get('id')
    short = m.get('short_name')
    trades = m.get('total_trades')
    bal = m.get('current_balance')
    print(f"  {mid:<25} | {short:<30} | Trades: {trades} | Saldo: ${bal}")

