with open('Web_Dashboard_Server.py', 'r', encoding='utf-8') as f:
    text = f.read()

dup = """@app.route('/api/debug/logs')
def api_debug_logs():
    def get_tail(fn, n=30):
        fp = os.path.join(BASE_DIR, fn)
        if not os.path.exists(fp): return "File not found"
        try:
            with open(fp, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
                return "".join(lines[-n:])
        except Exception as e:
            return f"Error reading log: {e}"
    return jsonify({
        "m15": get_tail("bot_m15_daemon.log"),
        "pro": get_tail("bot_m15_pro_daemon.log"),
        "tele_pro": read_telemetry_safely(os.path.join(BASE_DIR, "telemetry_m15_pro.json")),
        "tele_m15": read_telemetry_safely(os.path.join(BASE_DIR, "telemetry_m15.json")),
    })

"""

if dup in text:
    text = text.replace(dup, '')
    print('Removed duplicate api_debug_logs LF')
else:
    dup_crlf = dup.replace('\n', '\r\n')
    if dup_crlf in text:
        text = text.replace(dup_crlf, '')
        print('Removed duplicate api_debug_logs CRLF')
    else:
        print('Duplicate not found')

with open('Web_Dashboard_Server.py', 'w', encoding='utf-8') as f:
    f.write(text)

import shutil
shutil.copy2('Web_Dashboard_Server.py', 'mempermudah/Web_Dashboard_Server.py')
print('Mirrored to mempermudah')

