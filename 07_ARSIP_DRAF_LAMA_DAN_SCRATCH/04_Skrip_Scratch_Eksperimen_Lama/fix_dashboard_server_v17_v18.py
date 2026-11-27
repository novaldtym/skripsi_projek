import os

with open('Web_Dashboard_Server.py', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Patch get_portfolio_summary Skripsi V17
t1 = 'elif active_skripsi_id == "SKRIPSI-65F-OCT23":'
r1 = '''elif active_skripsi_id == "SKRIPSI-65F-V17":
        v17_sk_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V17.xlsx")
        if os.path.exists(v17_sk_excel):
            m15_t, m15_w, m15_b, m15_l, m15_wr, m15_pnl, m15_roi = read_sheet_stats(v17_sk_excel, 'Ringkasan_Statistik_Skripsi')
            sk_start_bal = 500.00
            sk_cur_bal = round(500.00 + m15_pnl, 2)
        else:
            m15_t, m15_w, m15_b, m15_l, m15_wr, m15_pnl, m15_roi = 0, 0, 0, 0, 0.0, 0.0, 0.0
            sk_start_bal, sk_cur_bal = 500.00, 500.00
        summary["current_phase"] = "Model Skripsi 65F Makro-Struktural (Ref 17)"
    elif active_skripsi_id == "SKRIPSI-65F-OCT23":'''

# 2. Patch get_portfolio_summary PRO V18
t2 = 'elif active_pro_id == "MASTER-65F-HORIZON32":'
r2 = '''elif active_pro_id == "PRO-73F-V18":
        v18_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V18.xlsx")
        if os.path.exists(v18_excel):
            pro_t, pro_w, pro_b, pro_l, pro_wr, pro_pnl, pro_roi = read_sheet_stats(v18_excel, 'Ringkasan_Statistik_PRO')
            pro_start_bal = 500.00
            pro_cur_bal = round(500.00 + pro_pnl, 2)
            pro_pf = round((pro_w * 8.50) / max(0.01, pro_l * 6.50), 2) if pro_t > 0 else 0.0
            pro_max_dd = 0.0
        else:
            pro_t, pro_w, pro_b, pro_l, pro_wr, pro_pnl, pro_roi, pro_pf, pro_max_dd = 0, 0, 0, 0, 0.0, 0.0, 0.0, 0.0, 0.0
            pro_start_bal, pro_cur_bal = 500.00, 500.00
        pro_model_name = "Model PRO 73F Institutional Makro (Ref 18)"
    elif active_pro_id == "MASTER-65F-HORIZON32":'''

# 3. Patch get_portfolio_journey PRO & Skripsi
t3 = 'elif active_pro_id == "PRO-73F-REALMACRO":'
r3 = '''elif active_pro_id == "PRO-73F-V18":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V18.xlsx")
            elif active_pro_id == "PRO-73F-REALMACRO":'''

t4 = 'elif active_skripsi_id == "SKRIPSI-65F-REALMACRO":'
r4 = '''elif active_skripsi_id == "SKRIPSI-65F-V17":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V17.xlsx")
                sheet_target = 'Trade_History_Skripsi'
            elif active_skripsi_id == "SKRIPSI-65F-REALMACRO":'''

if t1 in text:
    text = text.replace(t1, r1, 1)
    print("Patched 1: Skripsi V17 summary")
else:
    print("Failed to find t1")

if t2 in text:
    text = text.replace(t2, r2, 1)
    print("Patched 2: PRO V18 summary")
else:
    print("Failed to find t2")

if t3 in text:
    text = text.replace(t3, r3, 1)
    print("Patched 3: PRO V18 journey")
else:
    print("Failed to find t3")

if t4 in text:
    text = text.replace(t4, r4, 1)
    print("Patched 4: Skripsi V17 journey")
else:
    print("Failed to find t4")

with open('Web_Dashboard_Server.py', 'w', encoding='utf-8') as f:
    f.write(text)
print("Updated Web_Dashboard_Server.py successfully!")

