with open('Web_Dashboard_Server.py', 'r', encoding='utf-8') as f:
    text = f.read()

target = """if __name__ == '__main__':
    print("[Server] Menyiapkan secure Cloudflare Tunnel...")
    start_cloudflare_tunnel(port=5000, wait_seconds=6)
    print_banner()
    app.run(host='0.0.0.0', port=5000, debug=False)"""

replacement = """if __name__ == '__main__':
    try:
        print("[Server] Menyiapkan secure Cloudflare Tunnel...")
        start_cloudflare_tunnel(port=5000, wait_seconds=6)
    except Exception as e:
        print(f"[Server] Melewati Cloudflare Tunnel: {e}")
    print_banner()
    app.run(host='0.0.0.0', port=5000, debug=False)"""

if target in text:
    text = text.replace(target, replacement)
    with open('Web_Dashboard_Server.py', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Fixed main in Web_Dashboard_Server.py")
else:
    print("Target not found directly, checking normalized...")
    # normalize CRLF
    text_norm = text.replace('\r\n', '\n')
    if target in text_norm:
        text_norm = text_norm.replace(target, replacement)
        with open('Web_Dashboard_Server.py', 'w', encoding='utf-8') as f:
            f.write(text_norm)
        print("Fixed main in Web_Dashboard_Server.py with normalized CRLF")
    else:
        print("Still not found!")

