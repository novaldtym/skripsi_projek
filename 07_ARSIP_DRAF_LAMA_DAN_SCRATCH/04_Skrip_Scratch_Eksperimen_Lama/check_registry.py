import json
with open('d:/SKRIPSI INFORMATIKA/models_registry_full.json', 'r', encoding='utf-8') as f:
    d = json.load(f)
for m in d.get('models', []):
    if any(k in m.get('id', '') for k in ['V27', 'V28', 'PRO', 'SKRIPSI']):
        print(f"ID: {m.get('id'):15} | Path: {str(m.get('model_path')):35} | Name: {m.get('name')[:50]}")
