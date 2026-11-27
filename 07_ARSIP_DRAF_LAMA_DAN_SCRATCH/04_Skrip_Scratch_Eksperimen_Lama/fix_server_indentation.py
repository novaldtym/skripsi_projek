with open('Web_Dashboard_Server.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Fix ensure_trades_synced block
old_block_ensure = '''            active_skripsi_id = get_active_model_id('skripsi')
            if active_skripsi_id == "SKRIPSI-65F-V17":
                target_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V17.xlsx")
                sk_label = "Model Skripsi 65F Makro-Struktural (Ref 17 - Aligned Horizon and Whipsaw Suppression)"
                sk_sheet = "Trade_History_Skripsi"
                sk_sum = "Ringkasan_Statistik_Skripsi"
                sk_start = datetime.datetime(2026, 11, 4, 20, 30, 0)
            elif active_skripsi_id == "SKRIPSI-65F-V17":
        active_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V17.xlsx")
        active_skripsi_sheet = "Trade_History_Skripsi"
        active_skripsi_tag = "M15 Skripsi (65F Makro-Struktural V17)"
    elif active_skripsi_id == "SKRIPSI-65F-REALMACRO":'''

correct_block_ensure = '''            active_skripsi_id = get_active_model_id('skripsi')
            if active_skripsi_id == "SKRIPSI-65F-V17":
                target_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V17.xlsx")
                sk_label = "Model Skripsi 65F Makro-Struktural (Ref 17 - Aligned Horizon and Whipsaw Suppression)"
                sk_sheet = "Trade_History_Skripsi"
                sk_sum = "Ringkasan_Statistik_Skripsi"
                sk_start = datetime.datetime(2026, 11, 4, 20, 30, 0)
            elif active_skripsi_id == "SKRIPSI-65F-REALMACRO":'''

# What is actually in the file:
# Let's see:
text = text.replace('''            elif active_skripsi_id == "SKRIPSI-65F-V17":
        active_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V17.xlsx")
        active_skripsi_sheet = "Trade_History_Skripsi"
        active_skripsi_tag = "M15 Skripsi (65F Makro-Struktural V17)"
    elif active_skripsi_id == "SKRIPSI-65F-REALMACRO":''', '''            elif active_skripsi_id == "SKRIPSI-65F-REALMACRO":''')

text = text.replace('''            elif active_pro_id == "PRO-73F-V18":
        active_pro_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V18.xlsx")
        active_pro_tag = "Model PRO 73F Makro V18"
    elif active_pro_id == "PRO-73F-REALMACRO":''', '''            elif active_pro_id == "PRO-73F-REALMACRO":''')

# Now add in get_recent_trade_logs
target_rec_sk = '''    active_skripsi_id = get_active_model_id('skripsi')
    if active_skripsi_id == "SKRIPSI-65F-REALMACRO":'''

repl_rec_sk = '''    active_skripsi_id = get_active_model_id('skripsi')
    if active_skripsi_id == "SKRIPSI-65F-V17":
        active_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V17.xlsx")
        active_skripsi_sheet = "Trade_History_Skripsi"
        active_skripsi_tag = "M15 Skripsi (65F Makro-Struktural V17)"
    elif active_skripsi_id == "SKRIPSI-65F-REALMACRO":'''

if target_rec_sk in text:
    text = text.replace(target_rec_sk, repl_rec_sk, 1)

target_rec_pro = '''    active_pro_id = get_active_model_id('pro')
    if active_pro_id == "PRO-73F-REALMACRO":'''

repl_rec_pro = '''    active_pro_id = get_active_model_id('pro')
    if active_pro_id == "PRO-73F-V18":
        active_pro_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V18.xlsx")
        active_pro_tag = "Model PRO 73F Makro V18"
    elif active_pro_id == "PRO-73F-REALMACRO":'''

if target_rec_pro in text:
    text = text.replace(target_rec_pro, repl_rec_pro, 1)

with open('Web_Dashboard_Server.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("Web_Dashboard_Server.py cleaned successfully!")

