import json

with open('models_registry_full.json', encoding='utf-8') as f:
    data = json.load(f)

for m in data.get('models', []):
    ep = (m.get('excel_path') or '').lower()
    if 'm15_pro' in ep or 'pro_v28' in ep or 'skripsi_v27' in ep:
        print(f"ID: {m.get('id')} | Status: {m.get('status')} | Excel: {m.get('excel_path')} | Trades: {m.get('total_trades')} | Bal: {m.get('current_balance')}")
