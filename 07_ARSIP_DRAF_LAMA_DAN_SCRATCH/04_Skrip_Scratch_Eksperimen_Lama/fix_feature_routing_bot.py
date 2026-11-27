with open('Eksekusi_Otomatis_Trading_Bot.py', 'r', encoding='utf-8') as f:
    text = f.read()

target1 = 'if current_skripsi_id == "SKRIPSI-65F-REALMACRO" or "REALMACRO" in current_skripsi_id:'
repl1   = 'if current_skripsi_id in ["SKRIPSI-65F-V17", "SKRIPSI-65F-REALMACRO"] or "V17" in current_skripsi_id or "REALMACRO" in current_skripsi_id:'
if target1 in text:
    text = text.replace(target1, repl1, 1)
    with open('Eksekusi_Otomatis_Trading_Bot.py', 'w', encoding='utf-8') as f:
        f.write(text)
    print("SUCCESS: Eksekusi_Otomatis_Trading_Bot.py updated!")
else:
    print("Target 1 not found!")

with open('Eksekusi_Otomatis_Trading_Bot_M15_PRO.py', 'r', encoding='utf-8') as f:
    text_pro = f.read()

target2 = 'if current_model_id == "PRO-73F-REALMACRO":'
repl2   = 'if current_model_id in ["PRO-73F-V18", "PRO-73F-REALMACRO"] or "V18" in current_model_id:'
if target2 in text_pro:
    text_pro = text_pro.replace(target2, repl2, 1)
    with open('Eksekusi_Otomatis_Trading_Bot_M15_PRO.py', 'w', encoding='utf-8') as f:
        f.write(text_pro)
    print("SUCCESS: Eksekusi_Otomatis_Trading_Bot_M15_PRO.py updated!")
else:
    print("Target 2 not found!")

