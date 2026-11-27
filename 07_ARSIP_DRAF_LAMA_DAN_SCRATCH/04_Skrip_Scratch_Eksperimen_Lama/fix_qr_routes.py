with open('Web_Dashboard_Server.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Replace api_qrcode
old_qrcode = """@app.route('/api/qrcode')
def api_qrcode():
    \"\"\"Menghasilkan barcode QR Code PNG untuk di-scan oleh kamera smartphone.\"\"\"
    mode = request.args.get('mode', 'public')
    custom_url = request.args.get('url', '')
    if custom_url:
        target_url = custom_url
    elif mode == 'public':
        pub = get_public_url()
        if not pub:
            for _ in range(6):
                time.sleep(0.5)
                pub = get_public_url()
                if pub:
                    break
        target_url = pub if pub else f"http://{get_lan_ip()}:5000"
    else:
        target_url = f"http://{get_lan_ip()}:5000"
        
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(target_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f172a", back_color="#ffffff")
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    resp = send_file(buf, mimetype='image/png')
    resp.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    resp.headers['Pragma'] = 'no-cache'
    resp.headers['Expires'] = '0'
    return resp"""

new_qrcode = """@app.route('/api/qrcode')
def api_qrcode():
    \"\"\"Menghasilkan barcode QR Code untuk di-scan oleh kamera smartphone.\"\"\"
    mode = request.args.get('mode', 'public')
    custom_url = request.args.get('url', '')
    if custom_url:
        target_url = custom_url
    elif mode == 'public':
        pub = get_public_url()
        target_url = pub if pub else f"http://{get_lan_ip()}:5000"
    else:
        target_url = f"http://{get_lan_ip()}:5000"

    # 1. Coba PNG via Pillow
    try:
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=8,
            border=2,
        )
        qr.add_data(target_url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#0f172a", back_color="#ffffff")
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        buf.seek(0)
        resp = send_file(buf, mimetype='image/png')
        resp.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        return resp
    except Exception:
        pass

    # 2. Fallback Tanpa Pillow: Pure SVG Vector (100% Native Python Bebas Dependency)
    try:
        import qrcode.image.svg
        qr_svg = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=8,
            border=2,
            image_factory=qrcode.image.svg.SvgPathImage
        )
        qr_svg.add_data(target_url)
        qr_svg.make(fit=True)
        img_svg = qr_svg.make_image()
        buf_svg = io.BytesIO()
        img_svg.save(buf_svg)
        buf_svg.seek(0)
        resp = send_file(buf_svg, mimetype='image/svg+xml')
        resp.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        return resp
    except Exception:
        pass

    # 3. Fallback Eksternal: Redirect ke Public QR Generator API
    import urllib.parse
    from flask import redirect
    return redirect(f"https://api.qrserver.com/v1/create-qr-code/?size=250x250&data={urllib.parse.quote(target_url)}")"""

text = text.replace(old_qrcode, new_qrcode)

with open('Web_Dashboard_Server.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("Web_Dashboard_Server.py QR code routes updated successfully!")

