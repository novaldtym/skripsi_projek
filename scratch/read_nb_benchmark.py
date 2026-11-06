import json, sys
sys.stdout.reconfigure(encoding='utf-8')

with open(r'd:\SKRIPSI INFORMATIKA\Uji_Coba_LightGBM_XAUUSD.ipynb', 'r', encoding='utf-8') as f:
    nb = json.load(f)

for i in [14, 15, 16, 17, 18, 19, 20]:
    if i < len(nb['cells']):
        cell = nb['cells'][i]
        src = ''.join(cell.get('source', []))
        print(f"=== CELL {i} ({cell.get('cell_type')}) ===")
        print(src[:150])
        for out in cell.get('outputs', []):
            if 'text' in out:
                print("--- OUTPUT TEXT ---")
                print(''.join(out['text']))
            elif 'data' in out and 'text/plain' in out['data']:
                print("--- OUTPUT PLAIN ---")
                print(''.join(out['data']['text/plain']))
