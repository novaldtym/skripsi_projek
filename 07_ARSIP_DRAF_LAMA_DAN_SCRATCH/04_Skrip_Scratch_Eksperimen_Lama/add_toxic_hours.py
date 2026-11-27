with open('Eksekusi_Otomatis_Trading_Bot.py', 'r', encoding='utf-8') as f:
    text = f.read()

target = "FEATURES_57 = CANONICAL_65"
definition = """FEATURES_57 = CANONICAL_65

# Jam Sesi Toksik & Moderat (Berdasarkan Audit Likuiditas Pasar Nyata)
TOXIC_HOURS = [6, 9, 10, 13, 16, 19, 20, 21, 22]
MODERATE_HOURS = [8, 14, 17, 18]"""

if target in text:
    text = text.replace(target, definition)
    with open('Eksekusi_Otomatis_Trading_Bot.py', 'w', encoding='utf-8') as f:
        f.write(text)
    print("SUCCESS: Added TOXIC_HOURS to Eksekusi_Otomatis_Trading_Bot.py")
else:
    print("ERROR: target not found in Eksekusi_Otomatis_Trading_Bot.py")

# Also for PRO
with open('Eksekusi_Otomatis_Trading_Bot_M15_PRO.py', 'r', encoding='utf-8') as f:
    text_pro = f.read()

target_pro = "FEATURES_77 = ["
definition_pro = """# Jam Sesi Toksik & Moderat & Fallback Helpers
TOXIC_HOURS = [6, 9, 10, 13, 16, 19, 20, 21, 22]
MODERATE_HOURS = [8, 14, 17, 18]
macro_news = None
FEATURES_65 = CANONICAL_65
PRO_73_FEATS = rmp.FEATS_PRO_73
CLEAN_CAUSAL_FEATS = rmp.FEATS_PRO_73
extract_73_pro_features = rmp.extract_real_macro_features
extract_54_causal_clean_features = rmp.extract_real_macro_features
extract_65_features = rmp.extract_real_macro_features

FEATURES_77 = ["""

if target_pro in text_pro:
    text_pro = text_pro.replace(target_pro, definition_pro)
    with open('Eksekusi_Otomatis_Trading_Bot_M15_PRO.py', 'w', encoding='utf-8') as f:
        f.write(text_pro)
    print("SUCCESS: Added TOXIC_HOURS and aliases to Eksekusi_Otomatis_Trading_Bot_M15_PRO.py")
else:
    print("ERROR: target_pro not found in Eksekusi_Otomatis_Trading_Bot_M15_PRO.py")

