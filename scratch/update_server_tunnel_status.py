import os

target = """@app.route('/api/tunnel_status')
def api_tunnel_status():
    \"\"\"Mengembalikan status Cloudflare Tunnel publik & Wi-Fi lokal untuk barcode HP.\"\"\"
    pub = get_public_url()
    if not pub:
        try:
            from Cloudflare_Tunnel import start_cloudflare_tunnel
            threading.Thread(target=start_cloudflare_tunnel, kwargs={'port': 5000, 'wait_seconds': 8}, daemon=True).start()
        except Exception:
            pass
    lan = get_lan_ip()
    return jsonify({
        "public_url": pub or "",
        "mobile_url": f"http://{lan}:5000",
        "lan_ip": lan,
        "tunnel_online": bool(pub)
    })"""

replacement = """@app.route('/api/tunnel_status')
def api_tunnel_status():
    \"\"\"Mengembalikan status Tunnel publik statis & Wi-Fi lokal untuk barcode HP.\"\"\"
    pub = get_public_url()
    tunnel_active = False
    try:
        from Ngrok_Tunnel import is_tunnel_alive
        tunnel_active = is_tunnel_alive()
    except Exception:
        pass

    if not tunnel_active:
        try:
            from Cloudflare_Tunnel import start_cloudflare_tunnel
            threading.Thread(target=start_cloudflare_tunnel, kwargs={'port': 5000, 'wait_seconds': 8}, daemon=True).start()
        except Exception:
            pass

    lan = get_lan_ip()
    return jsonify({
        "public_url": pub or "",
        "mobile_url": f"http://{lan}:5000",
        "lan_ip": lan,
        "tunnel_online": tunnel_active
    })"""

for path in ['Web_Dashboard_Server.py', 'mempermudah/Web_Dashboard_Server.py']:
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            c = f.read()
        c_norm = c.replace('\r\n', '\n')
        t_norm = target.replace('\r\n', '\n')
        r_norm = replacement.replace('\r\n', '\n')
        if t_norm in c_norm:
            c_norm = c_norm.replace(t_norm, r_norm)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(c_norm)
            print(f"Updated {path}")
        else:
            print(f"Target not found in {path}")

