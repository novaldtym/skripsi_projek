import json

with open('models_registry_full.json', 'r', encoding='utf-8') as f:
    d = json.load(f)

print("MODELS IN models_registry_full.json:")
for i, m in enumerate(d.get('models', [])):
    mid = m.get('id')
    short = m.get('short_name')
    n_trades = len(m.get('trades', []))
    bal = m.get('current_balance')
    print(f"{i+1:2d}. id='{mid}' | short='{short}' | trades={n_trades} | bal={bal}")

if 'models' in d:
    print(f"\nTotal models: {len(d['models'])}")

