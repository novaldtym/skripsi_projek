with open('Eksekusi_Otomatis_Trading_Bot.py', 'r', encoding='utf-8') as f:
    code = f.read()

target = '''    if sk_id in ["SKRIPSI-65F-REALMACRO", "SKRIPSI-65F-PATHDEP"]:
        return {
            "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx"),
            "model_label": "Model Skripsi 65F Makro Riil Kausal (Ref 14 - Backbone Resmi S1)" if sk_id == "SKRIPSI-65F-REALMACRO" else "Model Skripsi 65F Kanonikal (Single Monolithic Architecture)",
            "sheet_title": "Trade_History_Skripsi",
            "summary_sheet_title": "Ringkasan_Statistik_Skripsi",
            "start_date": datetime(2026, 11, 2, 0, 0, 0)
        }'''

replacement = '''    if sk_id == "SKRIPSI-65F-REALMACRO":
        return {
            "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_RealMacro.xlsx"),
            "model_label": "Model Skripsi 65F Makro Riil Kausal (Ref 14 - Backbone Resmi S1)",
            "sheet_title": "Trade_History_Skripsi",
            "summary_sheet_title": "Ringkasan_Statistik_Skripsi",
            "start_date": datetime(2026, 11, 4, 18, 0, 0)
        }
    elif sk_id == "SKRIPSI-65F-PATHDEP":
        return {
            "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx"),
            "model_label": "Model Skripsi 65F Kanonikal (Single Monolithic Architecture)",
            "sheet_title": "Trade_History_Skripsi",
            "summary_sheet_title": "Ringkasan_Statistik_Skripsi",
            "start_date": datetime(2026, 11, 2, 0, 0, 0)
        }'''

if target in code:
    code = code.replace(target, replacement)
    with open('Eksekusi_Otomatis_Trading_Bot.py', 'w', encoding='utf-8') as f:
        f.write(code)
    print('[OK] SUCCESSFULLY PATCHED get_skripsi_sync_params in Eksekusi_Otomatis_Trading_Bot.py!')
else:
    print('[FAIL] TARGET NOT FOUND')

