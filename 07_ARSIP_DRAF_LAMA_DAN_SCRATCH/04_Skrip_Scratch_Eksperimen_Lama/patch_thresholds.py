import os, json

bot_pro_path = r"d:\SKRIPSI INFORMATIKA\Eksekusi_Otomatis_Trading_Bot_M15_PRO.py"
with open(bot_pro_path, 'r', encoding='utf-8') as f:
    text = f.read()

text = text.replace('CONF_ENTRY_MIN    = 62.0', 'CONF_ENTRY_MIN    = 54.5')
text = text.replace('"threshold_entry": 62.0', '"threshold_entry": 54.5')
text = text.replace('"threshold_sniper": 62.0', '"threshold_sniper": 54.5')

with open(bot_pro_path, 'w', encoding='utf-8') as f:
    f.write(text)

reg_path = r"d:\SKRIPSI INFORMATIKA\models_registry_full.json"
with open(reg_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

for m in data['models']:
    if m['id'] in ['SKRIPSI-65F-V19', 'PRO-73F-V20']:
        m['threshold'] = 54.5

with open(reg_path, 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=2)

print("Patch thresholds applied successfully!")

