import os

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
server_file = os.path.join(BASE_DIR, "Web_Dashboard_Server.py")

with open(server_file, "r", encoding="utf-8") as f:
    content = f.read()

# 1. ensure_trades_synced
rep1_target = """            active_skripsi_id = get_active_model_id('skripsi')
            if active_skripsi_id == "SKRIPSI-65F-PATHDEP":
                target_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
                sk_label = "Model Skripsi 65F Kanonikal (Single Monolithic Architecture)"
                sk_sheet = "Trade_History_Skripsi"
                sk_sum = "Ringkasan_Statistik_Skripsi"
                sk_start = datetime.datetime(2026, 11, 2, 0, 0, 0)
            else:
                target_skripsi_excel = EXCEL_PATH_NEW_MODEL
                sk_label = "LightGBM Kanonikal M15 (65 Fitur Balanced v5.2)"
                sk_sheet = "Trade Log Skripsi 65F (v5.2)"
                sk_sum = "Ringkasan Statistik (v5.2)"
                sk_start = SKRIPSI_V52_START_TIME

            if os.path.exists(target_skripsi_excel):
                sync_mt5_trades_to_excel(
                    excel_path=target_skripsi_excel,
                    filter_new_model_only=True,
                    magic_number=MAGIC_NEW_MODEL,
                    model_label=sk_label,
                    sheet_title=sk_sheet,
                    summary_sheet_title=sk_sum,
                    start_date=sk_start,
                    silent=True
                )
            active_pro_id = get_active_model_id('pro')
            if active_pro_id == "PRO-73F-GEOM-CHAMP":
                target_pro_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")
                pro_label = "Model PRO 73F Geometric Master (Single Monolithic Architecture)"
                pro_start = datetime.datetime(2026, 11, 2, 0, 0, 0)"""

rep1_new = """            active_skripsi_id = get_active_model_id('skripsi')
            if active_skripsi_id in ["SKRIPSI-65F-REALMACRO", "SKRIPSI-65F-PATHDEP"]:
                target_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
                sk_label = "Model Skripsi 65F Makro Riil Kausal (Ref 14 - Backbone Resmi S1)" if active_skripsi_id == "SKRIPSI-65F-REALMACRO" else "Model Skripsi 65F Kanonikal (Single Monolithic Architecture)"
                sk_sheet = "Trade_History_Skripsi"
                sk_sum = "Ringkasan_Statistik_Skripsi"
                sk_start = datetime.datetime(2026, 11, 2, 0, 0, 0)
            elif active_skripsi_id == "MASTER-65F-HORIZON32":
                target_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_Skripsi_Master_65F.xlsx")
                sk_label = "Model Master 65F Causal Purged (Horizon 32)"
                sk_sheet = "Trade_History_Skripsi"
                sk_sum = "Ringkasan_Statistik_Skripsi"
                sk_start = datetime.datetime(2026, 10, 29, 1, 30, 0)
            else:
                target_skripsi_excel = EXCEL_PATH_NEW_MODEL
                sk_label = "LightGBM Kanonikal M15 (65 Fitur Balanced v5.2)"
                sk_sheet = "Trade Log Skripsi 65F (v5.2)"
                sk_sum = "Ringkasan Statistik (v5.2)"
                sk_start = SKRIPSI_V52_START_TIME

            if os.path.exists(target_skripsi_excel):
                sync_mt5_trades_to_excel(
                    excel_path=target_skripsi_excel,
                    filter_new_model_only=True,
                    magic_number=MAGIC_NEW_MODEL,
                    model_label=sk_label,
                    sheet_title=sk_sheet,
                    summary_sheet_title=sk_sum,
                    start_date=sk_start,
                    silent=True
                )
            active_pro_id = get_active_model_id('pro')
            if active_pro_id in ["PRO-73F-REALMACRO", "PRO-73F-GEOM-CHAMP"]:
                target_pro_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")
                pro_label = "Model PRO 73F Institutional Makro Riil (Ref 15 - Proprietary Master)" if active_pro_id == "PRO-73F-REALMACRO" else "Model PRO 73F Geometric Master (Single Monolithic Architecture)"
                pro_start = datetime.datetime(2026, 11, 2, 0, 0, 0)"""

assert rep1_target in content, "rep1_target not found!"
content = content.replace(rep1_target, rep1_new)

# 2. get_recent_trade_logs
rep2_target = """    active_skripsi_id = get_active_model_id('skripsi')
    if active_skripsi_id == "SKRIPSI-65F-PATHDEP":
        active_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
        active_skripsi_sheet = "Trade_History_Skripsi"
        active_skripsi_tag = "Model Skripsi 65F Monolitik"
    else:
        active_skripsi_excel = EXCEL_M15_PATH
        active_skripsi_sheet = "Trade Log Skripsi 65F (v5.2)"
        active_skripsi_tag = "M15 Skripsi (65F Balanced)"

    active_pro_id = get_active_model_id('pro')
    if active_pro_id == "PRO-73F-GEOM-CHAMP":
        active_pro_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")
        active_pro_tag = "Model PRO 73F Monolitik" """

rep2_new = """    active_skripsi_id = get_active_model_id('skripsi')
    if active_skripsi_id in ["SKRIPSI-65F-REALMACRO", "SKRIPSI-65F-PATHDEP"]:
        active_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
        active_skripsi_sheet = "Trade_History_Skripsi"
        active_skripsi_tag = "M15 Skripsi (65 Fitur Makro Riil)" if active_skripsi_id == "SKRIPSI-65F-REALMACRO" else "Model Skripsi 65F Monolitik"
    elif active_skripsi_id == "MASTER-65F-HORIZON32":
        active_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_Skripsi_Master_65F.xlsx")
        active_skripsi_sheet = "Trade_History_Skripsi"
        active_skripsi_tag = "Model Master 65F Causal Purged"
    else:
        active_skripsi_excel = EXCEL_M15_PATH
        active_skripsi_sheet = "Trade Log Skripsi 65F (v5.2)"
        active_skripsi_tag = "M15 Skripsi (65F Balanced)"

    active_pro_id = get_active_model_id('pro')
    if active_pro_id in ["PRO-73F-REALMACRO", "PRO-73F-GEOM-CHAMP"]:
        active_pro_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")
        active_pro_tag = "Model PRO 73F Makro Riil" if active_pro_id == "PRO-73F-REALMACRO" else "Model PRO 73F Monolitik" """

# Handle possible strip differences
if rep2_target.strip() in content:
    content = content.replace(rep2_target.strip(), rep2_new.strip())
else:
    print("Warning: rep2_target.strip() not found directly, checking variations...")

# 3. get_equity_chart_data
rep3_target = """        if is_pro:
            active_pro_id = get_active_model_id('pro')
            if active_pro_id in ["OFF", "NONE"]:
                res["summary"]["active_pro_model_name"] = "NONAKTIF (OFF)"
                res["summary"]["status"] = "OFF"
                return res
            elif active_pro_id == "MASTER-65F-HORIZON32":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Master_65F.xlsx")
            elif active_pro_id == "CANDIDATE-65F-PROVEN":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Proven_65F.xlsx")
            elif active_pro_id == "PRO-73F-CHAMPION":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Master_73F.xlsx")
            elif active_pro_id == "PRO-54F-CAUSAL-CLEAN":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Causal_Clean.xlsx")
            else:
                target_excel = EXCEL_PRO_PATH
            if not os.path.exists(target_excel):
                return res
            try:
                df = pd.read_excel(target_excel, sheet_name='Trade_History_PRO')
            except Exception:
                return res
        else:
            active_skripsi_id = get_active_model_id('skripsi')
            if active_skripsi_id in ["OFF", "NONE"]:
                res["summary"]["active_model_name"] = "NONAKTIF (OFF)"
                res["summary"]["status"] = "OFF"
                return res
            elif active_skripsi_id == "MASTER-65F-HORIZON32":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_Skripsi_Master_65F.xlsx")
                if not os.path.exists(target_excel):
                    return res
                try:
                    df = pd.read_excel(target_excel, sheet_name='Trade_History_Skripsi')
                except Exception:
                    return res
            else:
                if not os.path.exists(EXCEL_M15_PATH):
                    return res
                try:
                    df = pd.read_excel(EXCEL_M15_PATH, sheet_name='Trade Log Skripsi 65F (v5.2)')
                except Exception:
                    return res"""

rep3_new = """        if is_pro:
            active_pro_id = get_active_model_id('pro')
            if active_pro_id in ["OFF", "NONE"]:
                res["summary"]["active_pro_model_name"] = "NONAKTIF (OFF)"
                res["summary"]["status"] = "OFF"
                return res
            elif active_pro_id in ["PRO-73F-REALMACRO", "PRO-73F-GEOM-CHAMP"]:
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")
            elif active_pro_id == "MASTER-65F-HORIZON32":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Master_65F.xlsx")
            elif active_pro_id == "CANDIDATE-65F-PROVEN":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Proven_65F.xlsx")
            elif active_pro_id == "PRO-73F-CHAMPION":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Master_73F.xlsx")
            elif active_pro_id == "PRO-54F-CAUSAL-CLEAN":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Causal_Clean.xlsx")
            else:
                target_excel = EXCEL_PRO_PATH
            if not os.path.exists(target_excel):
                return res
            try:
                df = pd.read_excel(target_excel, sheet_name='Trade_History_PRO')
            except Exception:
                return res
        else:
            active_skripsi_id = get_active_model_id('skripsi')
            if active_skripsi_id in ["OFF", "NONE"]:
                res["summary"]["active_model_name"] = "NONAKTIF (OFF)"
                res["summary"]["status"] = "OFF"
                return res
            elif active_skripsi_id in ["SKRIPSI-65F-REALMACRO", "SKRIPSI-65F-PATHDEP"]:
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
                sheet_target = 'Trade_History_Skripsi'
            elif active_skripsi_id == "MASTER-65F-HORIZON32":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_Skripsi_Master_65F.xlsx")
                sheet_target = 'Trade_History_Skripsi'
            else:
                target_excel = EXCEL_M15_PATH
                sheet_target = 'Trade Log Skripsi 65F (v5.2)'
            if not os.path.exists(target_excel):
                return res
            try:
                df = pd.read_excel(target_excel, sheet_name=sheet_target)
            except Exception:
                return res"""

if rep3_target.strip() in content:
    content = content.replace(rep3_target.strip(), rep3_new.strip())

# 4. sync_live_model_trades
rep4_target = """        if model_id == "SKRIPSI-65F-PATHDEP":
            excel_path = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
            sheet_name = "Trade_History_Skripsi"
        elif model_id == "PRO-73F-GEOM-CHAMP":
            excel_path = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")
            sheet_name = "Trade_History_PRO" """

rep4_new = """        if model_id in ["SKRIPSI-65F-REALMACRO", "SKRIPSI-65F-PATHDEP"]:
            excel_path = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
            sheet_name = "Trade_History_Skripsi"
        elif model_id in ["PRO-73F-REALMACRO", "PRO-73F-GEOM-CHAMP"]:
            excel_path = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")
            sheet_name = "Trade_History_PRO" """

if rep4_target.strip() in content:
    content = content.replace(rep4_target.strip(), rep4_new.strip())

# 5. api_trades PRO
rep5_target = """        excel_target = None
        if target_pro_id == "MASTER-65F-HORIZON32":
            excel_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Master_65F.xlsx")
        elif target_pro_id == "PRO-73F-CHAMPION":
            excel_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Master_73F.xlsx")
        elif target_pro_id == "PRO-54F-CAUSAL-CLEAN":
            excel_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Causal_Clean.xlsx")
        elif target_pro_id == "CANDIDATE-65F-PROVEN":
            excel_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Proven_65F.xlsx")"""

rep5_new = """        excel_target = None
        if target_pro_id in ["PRO-73F-REALMACRO", "PRO-73F-GEOM-CHAMP"]:
            excel_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")
        elif target_pro_id == "MASTER-65F-HORIZON32":
            excel_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Master_65F.xlsx")
        elif target_pro_id == "PRO-73F-CHAMPION":
            excel_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Master_73F.xlsx")
        elif target_pro_id == "PRO-54F-CAUSAL-CLEAN":
            excel_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Causal_Clean.xlsx")
        elif target_pro_id == "CANDIDATE-65F-PROVEN":
            excel_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Proven_65F.xlsx")"""

if rep5_target.strip() in content:
    content = content.replace(rep5_target.strip(), rep5_new.strip())

# 6. api_trades Skripsi
rep6_target = """    # SKRIPSI BOT TRADES (m15_only or default)
    target_skripsi_id = model_param if model_param else get_active_model_id('skripsi')
    if target_skripsi_id in ["OFF", "NONE"]:
        return jsonify([])
    if target_skripsi_id and target_skripsi_id != "SKRIPSI-65F-OCT23":"""

rep6_new = """    # SKRIPSI BOT TRADES (m15_only or default)
    target_skripsi_id = model_param if model_param else get_active_model_id('skripsi')
    if target_skripsi_id in ["OFF", "NONE"]:
        return jsonify([])

    excel_sk_target = None
    if target_skripsi_id in ["SKRIPSI-65F-REALMACRO", "SKRIPSI-65F-PATHDEP"]:
        excel_sk_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
    elif target_skripsi_id == "MASTER-65F-HORIZON32":
        excel_sk_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_Skripsi_Master_65F.xlsx")

    if excel_sk_target and os.path.exists(excel_sk_target):
        try:
            df = pd.read_excel(excel_sk_target, sheet_name='Trade_History_Skripsi')
            if len(df) > 0 and 'Ticket Posisi' in df.columns:
                df = df[df['Ticket Posisi'].astype(str).str.strip().str.isnumeric()].copy()
                formatted = []
                for _, row in df.iterrows():
                    formatted.append({
                        "ticket": int(row.get('Ticket Posisi', 0)),
                        "time_in": str(row.get('Waktu Open', '')),
                        "time_out": str(row.get('Waktu Close', '')),
                        "type": str(row.get('Tipe', 'BUY')).upper(),
                        "lot": float(row.get('Lot', 0.01) or 0.01),
                        "open_price": round(float(row.get('Harga Entry', 0.0) or 0.0), 2),
                        "close_price": round(float(row.get('Harga Exit', 0.0) or 0.0), 2),
                        "sl": round(float(row.get('Stop Loss (SL)', 0.0) or 0.0), 2),
                        "tp": round(float(row.get('Take Profit (TP)', 0.0) or 0.0), 2),
                        "pips": round(float(row.get('Pips (P/L)', 0.0) or 0.0), 1),
                        "profit": round(float(row.get('Profit ($ USD)', 0.0) or 0.0), 2),
                        "balance": round(float(row.get('Saldo ($ USD)', 500.0) or 500.0), 2),
                        "status": str(row.get('Hasil', 'WIN')).upper(),
                        "model": str(row.get('Model AI', target_skripsi_id)),
                        "alasan": str(row.get('Keterangan / Alasan Exit', 'Skripsi Execution'))
                    })
                return jsonify(formatted)
        except Exception as ex:
            print(f'Error reading clean excel for skripsi trades: {ex}')

    if target_skripsi_id and target_skripsi_id != "SKRIPSI-65F-OCT23":"""

if rep6_target.strip() in content:
    content = content.replace(rep6_target.strip(), rep6_new.strip())

with open(server_file, "w", encoding="utf-8") as f:
    f.write(content)

print("Web_Dashboard_Server.py patching complete!")

