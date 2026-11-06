with open('Web_Dashboard_Server.py', 'r', encoding='utf-8') as f:
    text = f.read()

dangling = '''    return jsonify({
        "m15": get_tail("bot_m15_daemon.log"),
        "pro": get_tail("bot_m15_pro_daemon.log"),
        "tele_pro": read_telemetry_safely(os.path.join(BASE_DIR, "telemetry_m15_pro.json")),
        "tele_m15": read_telemetry_safely(os.path.join(BASE_DIR, "telemetry_m15.json")),
    })
    except Exception as e:
        return jsonify({"error": str(e), "models": []}), 500'''

clean = '''    return jsonify({
        "m15": get_tail("bot_m15_daemon.log"),
        "pro": get_tail("bot_m15_pro_daemon.log"),
        "tele_pro": read_telemetry_safely(os.path.join(BASE_DIR, "telemetry_m15_pro.json")),
        "tele_m15": read_telemetry_safely(os.path.join(BASE_DIR, "telemetry_m15.json")),
    })'''

if dangling in text:
    text = text.replace(dangling, clean, 1)
    print("Cleaned dangling except")
else:
    # check CRLF
    dangling_crlf = dangling.replace('\n', '\r\n')
    clean_crlf = clean.replace('\n', '\r\n')
    if dangling_crlf in text:
        text = text.replace(dangling_crlf, clean_crlf, 1)
        print("Cleaned dangling except CRLF")
    else:
        print("Dangling not matched")

with open('Web_Dashboard_Server.py', 'w', encoding='utf-8') as f:
    f.write(text)

import shutil
shutil.copy2('Web_Dashboard_Server.py', 'mempermudah/Web_Dashboard_Server.py')
print("Mirrored to mempermudah/Web_Dashboard_Server.py")
