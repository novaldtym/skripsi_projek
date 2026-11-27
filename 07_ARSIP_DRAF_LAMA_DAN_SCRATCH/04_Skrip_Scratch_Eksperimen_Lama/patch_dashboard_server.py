import os, sys

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
server_file = os.path.join(BASE_DIR, "Web_Dashboard_Server.py")

with open(server_file, "r", encoding="utf-8") as f:
    code = f.read()

# Normalize line endings to \n for consistent replacement
code_norm = code.replace("\r\n", "\n")

# 1. Add helper functions get_active_model_info and get_active_excel_paths after imports/constants
anchor_helper = "EXCEL_EVAL_PATH     = os.path.join(BASE_DIR, \"Evaluasi_Skenario_Trade.xlsx\")\nCSV_EVAL_PATH       = os.path.join(BASE_DIR, \"Evaluasi_Skenario_Trade.csv\")"

helpers_code = """EXCEL_EVAL_PATH     = os.path.join(BASE_DIR, "Evaluasi_Skenario_Trade.xlsx")
CSV_EVAL_PATH       = os.path.join(BASE_DIR, "Evaluasi_Skenario_Trade.csv")

def get_active_model_info():
    state_file = os.path.join(BASE_DIR, "active_model_state.json")
    if os.path.exists(state_file):
        try:
            with open(state_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "active_skripsi_model_id": "SKRIPSI-65F-V19",
        "active_skripsi_model_name": "Model Skripsi 65F Boundary-Aware (Ref 19)",
        "active_pro_model_id": "PRO-73F-V20",
        "active_pro_model_name": "Model PRO 73F Institutional Boundary-Aware (Ref 20)"
    }

def get_active_excel_paths():
    info = get_active_model_info()
    sk_id = info.get("active_skripsi_model_id", "SKRIPSI-65F-V19")
    pro_id = info.get("active_pro_model_id", "PRO-73F-V20")
    
    if sk_id == "SKRIPSI-65F-V19":
        excel_sk = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V19.xlsx")
    elif sk_id == "SKRIPSI-65F-V17":
        excel_sk = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V17.xlsx")
    elif sk_id == "SKRIPSI-65F-PATHDEP":
        excel_sk = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
    elif sk_id == "SKRIPSI-65F-REALMACRO":
        excel_sk = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx")
    else:
        excel_sk = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V19.xlsx")

    if pro_id == "PRO-73F-V20":
        excel_pro = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V20.xlsx")
    elif pro_id == "PRO-73F-V18":
        excel_pro = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V18.xlsx")
    elif pro_id == "PRO-73F-GEOM-CHAMP":
        excel_pro = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")
    elif pro_id == "PRO-73F-REALMACRO":
        excel_pro = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO.xlsx")
    else:
        excel_pro = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V20.xlsx")
        
    return excel_sk, excel_pro"""

if anchor_helper in code_norm:
    code_norm = code_norm.replace(anchor_helper, helpers_code)
    print("Helper functions inserted.")
else:
    print("Warning: anchor_helper not found!")

# 2. Update read_sheet_stats and get_portfolio_summary
old_summary_block = """    def read_sheet_stats(path, sheet_name):
        trades, wins, beps, losses, profit = 0, 0, 0, 0, 0.0
        if os.path.exists(path):
            try:
                wb = openpyxl.load_workbook(path, data_only=True)
                if sheet_name in wb.sheetnames:
                    ws = wb[sheet_name]
                    for r in range(1, ws.max_row + 1):
                        lbl = str(ws.cell(r, 1).value or '')
                        val = ws.cell(r, 2).value
                        if "Total Trade Otomatis Selesai" in lbl and val:
                            try: trades = int(str(val).replace('Trade', '').strip())
                            except Exception: pass
                        elif "Jumlah Trade WIN" in lbl and val:
                            try: wins = int(str(val).replace('Trade', '').strip())
                            except Exception: pass
                        elif "Jumlah Trade BEP" in lbl and val:
                            try: beps = int(str(val).replace('Trade', '').strip())
                            except Exception: pass
                        elif "Jumlah Trade LOSS" in lbl and val:
                            try: losses = int(str(val).replace('Trade', '').strip())
                            except Exception: pass
                        elif "Total Akumulasi Profit" in lbl and val:
                            try: 
                                s_val = str(val).replace('$', '').replace('USD', '').replace('+', '').strip()
                                profit = float(s_val)
                            except Exception: pass
            except Exception as e:
                print(f"Error reading {path}: {e}")
        decided = wins + losses
        # Win Rate Murni: Win / (Win + Loss), BEP dihitung Netral
        wr = round((wins / decided * 100), 1) if decided > 0 else 0.0
        roi = round((profit / summary["starting_balance"] * 100), 2)
        return trades, wins, beps, losses, wr, round(profit, 2), roi

    # 1. BACA KHUSUS M15 (FOKUS UTAMA SKRIPSI: PURE 100 TRADES v4.2)
    m15_t, m15_w, m15_b, m15_l, m15_wr, m15_pnl, m15_roi = read_sheet_stats(EXCEL_M15_PATH, 'Ringkasan Statistik (v4.2)')
    summary["current_phase"] = "Pure 100 Trades (M15 v5.2 + DXY SMT POI)"
    summary["phase_target"] = "100 Trade"

    summary["skripsi_trades"] = m15_t
    summary["skripsi_wins"] = m15_w
    summary["skripsi_beps"] = m15_b
    summary["skripsi_losses"] = m15_l
    summary["skripsi_win_rate"] = m15_wr
    summary["skripsi_net_profit"] = m15_pnl
    summary["skripsi_roi_pct"] = m15_roi

    # Target Skripsi (0 / 100 Trade) dan metrik utama hanya membaca M15!
    summary["total_trades"] = m15_t
    summary["win_trades"] = m15_w
    summary["bep_trades"] = m15_b
    summary["loss_trades"] = m15_l
    summary["win_rate"] = m15_wr
    summary["net_profit"] = m15_pnl
    summary["roi_pct"] = m15_roi

    # SALDO BOT SESUNGGUHNYA (100% SINGKRON DENGAN EQUITY CURVE & LOG TRADE)
    summary["current_balance"] = round(summary["starting_balance"] + summary["net_profit"], 2)
    summary["equity"] = round(summary["current_balance"] + summary.get("floating_profit", 0.0), 2)

    # 2. BACA KHUSUS M5 (EKSPERIMEN TAMBAHAN / TIDAK DIHITUNG KE TARGET SKRIPSI)
    m5_t, m5_w, m5_b, m5_l, m5_wr, m5_pnl, m5_roi = read_sheet_stats(EXCEL_M5_PATH, 'Ringkasan Statistik (v4.1)')
    summary["m5_trades"] = m5_t
    summary["m5_wins"] = m5_w
    summary["m5_losses"] = m5_l
    summary["m5_win_rate"] = m5_wr
    summary["m5_net_profit"] = m5_pnl

    # 2b. BACA KHUSUS PROPRIETARY PRO (V5.4 / 77 FITUR - $500 ALOKASI MANDIRI)
    pro_t, pro_w, pro_b, pro_l, pro_wr, pro_pnl, pro_roi = read_sheet_stats(EXCEL_PRO_PATH, 'Ringkasan_Statistik_PRO')"""

new_summary_block = """    def read_sheet_stats_multi(path, possible_sheets):
        trades, wins, beps, losses, profit = 0, 0, 0, 0, 0.0
        if os.path.exists(path):
            try:
                wb = openpyxl.load_workbook(path, data_only=True)
                target_sheet = None
                for s in possible_sheets:
                    if s in wb.sheetnames:
                        target_sheet = s
                        break
                if target_sheet:
                    ws = wb[target_sheet]
                    for r in range(1, ws.max_row + 1):
                        lbl = str(ws.cell(r, 1).value or '')
                        val = ws.cell(r, 2).value
                        if ("Total Trade" in lbl or "Total Trades" in lbl) and val is not None:
                            try: trades = int(str(val).replace('Trades', '').replace('Trade', '').strip())
                            except Exception: pass
                        elif ("WIN" in lbl or "Menang" in lbl) and val is not None:
                            try: wins = int(str(val).replace('Trades', '').replace('Trade', '').strip())
                            except Exception: pass
                        elif ("BEP" in lbl or "Impas" in lbl) and val is not None:
                            try: beps = int(str(val).replace('Trades', '').replace('Trade', '').strip())
                            except Exception: pass
                        elif ("LOSS" in lbl or "Kalah" in lbl) and val is not None:
                            try: losses = int(str(val).replace('Trades', '').replace('Trade', '').strip())
                            except Exception: pass
                        elif ("Total Akumulasi Profit" in lbl or "Total Profit/Loss" in lbl) and val is not None:
                            try: 
                                s_val = str(val).replace('$', '').replace('USD', '').replace('+', '').strip()
                                profit = float(s_val)
                            except Exception: pass
            except Exception as e:
                print(f"Error reading {path}: {e}")
        decided = wins + losses
        wr = round((wins / decided * 100), 1) if decided > 0 else 0.0
        roi = round((profit / summary["starting_balance"] * 100), 2)
        return trades, wins, beps, losses, wr, round(profit, 2), roi

    # Dapatkan file excel aktif sesuai model yang dipilih di active_model_state
    excel_sk, excel_pro = get_active_excel_paths()
    model_info = get_active_model_info()

    # 1. BACA KHUSUS M15 (SKRIPSI)
    m15_t, m15_w, m15_b, m15_l, m15_wr, m15_pnl, m15_roi = read_sheet_stats_multi(excel_sk, ['Ringkasan_Statistik_Skripsi', 'Ringkasan Statistik (v4.2)', 'Ringkasan Statistik'])
    summary["current_phase"] = model_info.get("active_skripsi_model_name", "Model Skripsi 65F Boundary-Aware (Ref 19)")
    summary["phase_target"] = "100 Trade"

    summary["skripsi_trades"] = m15_t
    summary["skripsi_wins"] = m15_w
    summary["skripsi_beps"] = m15_b
    summary["skripsi_losses"] = m15_l
    summary["skripsi_win_rate"] = m15_wr
    summary["skripsi_net_profit"] = m15_pnl
    summary["skripsi_roi_pct"] = m15_roi

    summary["total_trades"] = m15_t
    summary["win_trades"] = m15_w
    summary["bep_trades"] = m15_b
    summary["loss_trades"] = m15_l
    summary["win_rate"] = m15_wr
    summary["net_profit"] = m15_pnl
    summary["roi_pct"] = m15_roi

    summary["current_balance"] = round(summary["starting_balance"] + summary["net_profit"], 2)
    summary["equity"] = round(summary["current_balance"] + summary.get("floating_profit", 0.0), 2)

    # 2. BACA KHUSUS M5
    m5_t, m5_w, m5_b, m5_l, m5_wr, m5_pnl, m5_roi = read_sheet_stats_multi(EXCEL_M5_PATH, ['Ringkasan Statistik (v4.1)', 'Ringkasan_Statistik_M5'])
    summary["m5_trades"] = m5_t
    summary["m5_wins"] = m5_w
    summary["m5_losses"] = m5_l
    summary["m5_win_rate"] = m5_wr
    summary["m5_net_profit"] = m5_pnl

    # 2b. BACA KHUSUS PROPRIETARY PRO ($500 ALOKASI MANDIRI)
    pro_t, pro_w, pro_b, pro_l, pro_wr, pro_pnl, pro_roi = read_sheet_stats_multi(excel_pro, ['Ringkasan_Statistik_PRO', 'Ringkasan Statistik (PRO)'])"""

if old_summary_block in code_norm:
    code_norm = code_norm.replace(old_summary_block, new_summary_block)
    print("get_portfolio_summary updated.")
else:
    print("Warning: old_summary_block not found!")

# 3. Update ensure_trades_synced
old_sync_block = """            from Auto_Logger_Forward_Testing import sync_mt5_trades_to_excel, EXCEL_PATH_NEW_MODEL, MAGIC_NEW_MODEL
            sync_mt5_trades_to_excel(
                excel_path=EXCEL_PATH_NEW_MODEL,
                filter_new_model_only=True,
                magic_number=MAGIC_NEW_MODEL,
                model_label="LightGBM M15 v3.7 (Wide SL + RRR 2.5 + Sniper)",
                silent=True
            )
            if os.path.exists(EXCEL_PRO_PATH):
                sync_mt5_trades_to_excel(
                    excel_path=EXCEL_PRO_PATH,
                    magic_number=MAGIC_M15_PRO,
                    model_label="PRO V6 Dual-Engine (Hybrid Trend & Reversal)",
                    sheet_title="Trade_History_PRO",
                    summary_sheet_title="Ringkasan_Statistik_PRO",
                    silent=True
                )"""

new_sync_block = """            from Auto_Logger_Forward_Testing import sync_mt5_trades_to_excel
            excel_sk, excel_pro = get_active_excel_paths()
            info = get_active_model_info()
            if os.path.exists(excel_sk):
                sync_mt5_trades_to_excel(
                    excel_path=excel_sk,
                    filter_new_model_only=True,
                    magic_number=123242,
                    model_label=info.get("active_skripsi_model_name", "Model Skripsi 65F Boundary-Aware (Ref 19)"),
                    sheet_title="Trade_History_Skripsi",
                    summary_sheet_title="Ringkasan_Statistik_Skripsi",
                    silent=True
                )
            if os.path.exists(excel_pro):
                sync_mt5_trades_to_excel(
                    excel_path=excel_pro,
                    magic_number=155701,
                    model_label=info.get("active_pro_model_name", "Model PRO 73F Institutional Boundary-Aware (Ref 20)"),
                    sheet_title="Trade_History_PRO",
                    summary_sheet_title="Ringkasan_Statistik_PRO",
                    silent=True
                )"""

if old_sync_block in code_norm:
    code_norm = code_norm.replace(old_sync_block, new_sync_block)
    print("ensure_trades_synced updated.")
else:
    print("Warning: old_sync_block not found!")

# 4. Update get_recent_trade_logs configs
old_trade_configs = """    configs = [
        (EXCEL_M15_PATH, "Trade Log Pure 100 (v4.2)", "M15 v4.2 (Pure 100)"),
        (EXCEL_PRO_PATH, "Trade_Log_PRO", "Proprietary PRO (V5.4)"),
        (EXCEL_PRO_PATH, "Trade_History_PRO", "Proprietary PRO (V5.4)")
    ]"""

new_trade_configs = """    excel_sk, excel_pro = get_active_excel_paths()
    info = get_active_model_info()
    sk_label = info.get("active_skripsi_model_name", "M15 Skripsi")
    pro_label = info.get("active_pro_model_name", "Proprietary PRO")
    configs = [
        (excel_sk, "Trade_History_Skripsi", sk_label),
        (excel_sk, "Trade Log Pure 100 (v4.2)", sk_label),
        (excel_pro, "Trade_History_PRO", pro_label),
        (excel_pro, "Trade_Log_PRO", pro_label)
    ]"""

if old_trade_configs in code_norm:
    code_norm = code_norm.replace(old_trade_configs, new_trade_configs)
    print("get_recent_trade_logs configs updated.")
else:
    print("Warning: old_trade_configs not found!")

# 5. Update get_portfolio_journey
old_journey_load = """        is_pro = bot_filter.lower() in ['pro', 'pro_only', 'proprietary', 'proprietary_only', 'm15_pro_only']
        if is_pro:
            if not os.path.exists(EXCEL_PRO_PATH):
                return res
            df = pd.read_excel(EXCEL_PRO_PATH, sheet_name='Trade_History_PRO')
        else:
            if not os.path.exists(CSV_EVAL):
                return res
            df = pd.read_csv(CSV_EVAL)"""

new_journey_load = """        is_pro = bot_filter.lower() in ['pro', 'pro_only', 'proprietary', 'proprietary_only', 'm15_pro_only']
        excel_sk, excel_pro = get_active_excel_paths()
        target_excel = excel_pro if is_pro else excel_sk
        target_sheet = 'Trade_History_PRO' if is_pro else 'Trade_History_Skripsi'

        if not os.path.exists(target_excel):
            return res
        try:
            df = pd.read_excel(target_excel, sheet_name=target_sheet)
        except Exception:
            try:
                df = pd.read_excel(target_excel)
            except Exception:
                return res"""

if old_journey_load in code_norm:
    code_norm = code_norm.replace(old_journey_load, new_journey_load)
    print("get_portfolio_journey updated.")
else:
    print("Warning: old_journey_load not found!")

# 6. Add endpoints: /api/models/registry, /api/models/activate, /api/models/trades/<model_id>
model_api_routes = """
@app.route('/api/models/registry')
def api_models_registry():
    reg_path = os.path.join(BASE_DIR, 'models_registry_full.json')
    if not os.path.exists(reg_path):
        return jsonify({"error": "models_registry_full.json not found", "models": []}), 404
    try:
        with open(reg_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        state_info = get_active_model_info()
        data['active_skripsi_model_id'] = state_info.get('active_skripsi_model_id', 'SKRIPSI-65F-V19')
        data['active_pro_model_id'] = state_info.get('active_pro_model_id', 'PRO-73F-V20')
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e), "models": []}), 500

@app.route('/api/models/activate', methods=['POST'])
def api_models_activate():
    payload = request.get_json() or {}
    model_id = payload.get('model_id', '')
    target_engine = payload.get('target_engine', 'skripsi').lower()
    
    state_file = os.path.join(BASE_DIR, 'active_model_state.json')
    state = get_active_model_info()
    
    if target_engine in ['skripsi', 'm15']:
        state['active_skripsi_model_id'] = model_id
        state['active_model_id'] = model_id
    elif target_engine in ['pro', 'm15_pro']:
        state['active_pro_model_id'] = model_id
    
    state['updated_at'] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(state_file, 'w', encoding='utf-8') as f:
        json.dump(state, f, indent=2)
        
    return jsonify({"status": "success", "model_id": model_id, "target_engine": target_engine})

@app.route('/api/models/trades/<model_id>')
def api_model_trades(model_id):
    reg_path = os.path.join(BASE_DIR, 'models_registry_full.json')
    if not os.path.exists(reg_path):
        return jsonify([])
    try:
        with open(reg_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        m_cfg = next((m for m in data.get('models', []) if m.get('id') == model_id), None)
        if not m_cfg:
            return jsonify([])
        excel_name = m_cfg.get('excel_path') or ''
        excel_file = os.path.join(BASE_DIR, excel_name)
        if not os.path.exists(excel_file):
            return jsonify([])
            
        wb = openpyxl.load_workbook(excel_file, data_only=True)
        # Find trade sheet
        target_ws = None
        for s in ['Trade_History_Skripsi', 'Trade_History_PRO', 'Trade Log Pure 100 (v4.2)', 'Trade Log Skripsi 65F (v5.2)', 'Trade_Log_PRO']:
            if s in wb.sheetnames:
                target_ws = wb[s]
                break
        if not target_ws:
            target_ws = wb[wb.sheetnames[0]]
            
        trades = []
        headers = [str(target_ws.cell(1, col).value or '').strip() for col in range(1, target_ws.max_column + 1)]
        for r in range(2, target_ws.max_row + 1):
            row_vals = [target_ws.cell(r, col).value for col in range(1, target_ws.max_column + 1)]
            if not any(row_vals): continue
            row_dict = dict(zip(headers, row_vals))
            ticket = str(row_dict.get('Ticket Posisi') or row_dict.get('Order Ticket') or str(r)).strip()
            if not ticket or ticket.lower() in ['none', 'nan', '']: continue
            trades.append(row_dict)
            
        return jsonify(trades)
    except Exception as e:
        print(f"Error fetching trades for {model_id}: {e}")
        return jsonify([])
"""

if "@app.route('/api/models/registry')" not in code_norm:
    # Insert before if __name__ == '__main__':
    anchor_main = "if __name__ == '__main__':"
    if anchor_main in code_norm:
        code_norm = code_norm.replace(anchor_main, model_api_routes + "\n" + anchor_main)
        print("Model API routes inserted.")
    else:
        code_norm += model_api_routes
        print("Model API routes appended.")

with open(server_file, "w", encoding="utf-8", newline="\r\n") as f:
    f.write(code_norm)

print("Web_Dashboard_Server.py patched successfully!")

