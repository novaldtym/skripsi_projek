import json

with open('models_registry_full.json', 'r', encoding='utf-8') as f:
    d = json.load(f)

for idx, m in enumerate(d['models'], 1):
    mid = m.get('id', '')
    name = m.get('name', '')
    short = m.get('short_name', '')
    badge = m.get('badge', '')
    ref = m.get('ref_id', '')
    print(f"[{idx:02d}] ID: {mid:<22} | Ref: {str(ref):<6} | Short: {str(short):<30} | Badge: {str(badge):<15} | Name: {name[:50]}")

