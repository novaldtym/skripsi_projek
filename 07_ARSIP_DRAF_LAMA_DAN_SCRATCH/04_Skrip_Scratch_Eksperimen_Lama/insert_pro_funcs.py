with open('Eksekusi_Otomatis_Trading_Bot_M15_PRO.py', 'r', encoding='utf-8') as f:
    text = f.read()

snippet = """
def write_telemetry_pro(data):
    try:
        temp_path = TELEMETRY_PATH + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(temp_path, TELEMETRY_PATH)
    except Exception:
        pass

def get_best_filling_mode():
    try:
        s_info = mt5.symbol_info(SYMBOL)
        if s_info:
            if s_info.filling_mode == 1:
                return mt5.ORDER_FILLING_FOK
            elif s_info.filling_mode == 2:
                return mt5.ORDER_FILLING_IOC
            elif s_info.filling_mode == 4:
                return mt5.ORDER_FILLING_RETURN
    except Exception:
        pass
    return mt5.ORDER_FILLING_IOC

def connect_mt5_pro():
    global SYMBOL
    log_pro("Menghubungkan ke Terminal MetaTrader 5...")
    if not mt5.initialize():
        if not mt5.initialize(path=ACTIVE_MT5_PATH):
            log_pro(f"GAGAL Inisialisasi MT5: {mt5.last_error()}")
            return False

    acc = mt5.account_info()
    if acc:
        log_pro(f"[OK] TERHUBUNG MT5 PRO! Akun: {acc.login} | Server: {acc.server} | Saldo: ${acc.balance:.2f} {acc.currency}")
    
    if not mt5.symbol_info(SYMBOL):
        if mt5.symbol_info("XAUUSDm"):
            SYMBOL = "XAUUSDm"
        elif mt5.symbol_info("GOLD"):
            SYMBOL = "GOLD"
    mt5.symbol_select(SYMBOL, True)
    return True
"""

marker = "def close_position_market_pro"
if marker in text:
    idx = text.find(marker)
    new_text = text[:idx] + snippet + "\n" + text[idx:]
    with open('Eksekusi_Otomatis_Trading_Bot_M15_PRO.py', 'w', encoding='utf-8') as f:
        f.write(new_text)
    print("Successfully inserted functions into PRO script!")
else:
    print("Marker not found!")

