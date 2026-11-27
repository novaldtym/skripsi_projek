with open('d:/SKRIPSI INFORMATIKA/Eksekusi_Otomatis_Trading_Bot_M15_PRO.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()
for i, line in enumerate(lines[:300]):
    if any(k in line for k in ['load', 'predict', 'model_path', 'pkl', 'Booster', 'active_model_state']):
        print(f"{i+1}: {line.strip()}")
