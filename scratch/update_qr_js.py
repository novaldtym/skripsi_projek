import os

for path in ['static/app.js', 'mempermudah/static/app.js']:
    if not os.path.exists(path):
        continue
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Add onerror to qrImg
    target1 = 'qrImg.src = `/api/qrcode?mode=public&url=${encodeURIComponent(pubUrl)}`;'
    repl1 = 'qrImg.onerror = function() { this.onerror = null; this.src = "https://api.qrserver.com/v1/create-qr-code/?size=250x250&data=" + encodeURIComponent(pubUrl); };\n                qrImg.src = `/api/qrcode?mode=public&url=${encodeURIComponent(pubUrl)}`;'

    target2 = 'qrImg.src = `/api/qrcode?mode=local&url=${encodeURIComponent(locUrl)}`;'
    repl2 = 'qrImg.onerror = function() { this.onerror = null; this.src = "https://api.qrserver.com/v1/create-qr-code/?size=250x250&data=" + encodeURIComponent(locUrl); };\n            qrImg.src = `/api/qrcode?mode=local&url=${encodeURIComponent(locUrl)}`;'

    content = content.replace(target1, repl1).replace(target2, repl2)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"Updated {path}")

