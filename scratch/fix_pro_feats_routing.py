with open('Eksekusi_Otomatis_Trading_Bot_M15_PRO.py', 'r', encoding='utf-8') as f:
    text = f.read()

target = '            if current_model_id in ["PRO-79F-V21", "PRO-73F-REALMACRO"] or "V18" in current_model_id:\n                df_feats = rmp.extract_real_macro_features(df_m, df_1, df_4, df_x, df_d)\n                feats_to_use = rmp.FEATS_PRO_73'

replacement = '            if current_model_id in ["PRO-79F-V21", "PRO-79F-SLANTED"] or "79F" in current_model_id or "V21" in current_model_id:\n                df_feats = rmp.extract_real_macro_features(df_m, df_1, df_4, df_x, df_d)\n                feats_to_use = rmp.FEATS_PRO_79\n            elif current_model_id in ["PRO-73F-V20", "PRO-73F-REALMACRO"] or "V18" in current_model_id:\n                df_feats = rmp.extract_real_macro_features(df_m, df_1, df_4, df_x, df_d)\n                feats_to_use = rmp.FEATS_PRO_73'

target_crlf = target.replace('\n', '\r\n')
replacement_crlf = replacement.replace('\n', '\r\n')

if target_crlf in text:
    text = text.replace(target_crlf, replacement_crlf, 1)
    print("Replaced CRLF")
elif target in text:
    text = text.replace(target, replacement, 1)
    print("Replaced LF")
else:
    print("Target not found!")

with open('Eksekusi_Otomatis_Trading_Bot_M15_PRO.py', 'w', encoding='utf-8') as f:
    f.write(text)

import shutil
shutil.copy2('Eksekusi_Otomatis_Trading_Bot_M15_PRO.py', 'mempermudah/Eksekusi_Otomatis_Trading_Bot_M15_PRO.py')
print("Mirrored to mempermudah/Eksekusi_Otomatis_Trading_Bot_M15_PRO.py")

