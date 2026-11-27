import urllib.request, json

BASE_LAN = "http://192.168.0.169:5000"
BASE_NGROK = "https://refinish-deduce-feline.ngrok-free.dev"
HEADERS = {"User-Agent": "Diag/1.0", "ngrok-skip-browser-warning": "true"}

for label, base in [("LAN", BASE_LAN), ("NGROK", BASE_NGROK)]:
    print(f"\n=== TEST {label} ({base}) ===")
    for ep in ["/", "/api/summary", "/api/status", "/api/tunnel_status"]:
        try:
            req = urllib.request.Request(base + ep, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=12) as r:
                body = r.read().decode("utf-8", errors="replace")
                print(f"  {ep}: HTTP {r.status} | Len={len(body)}")
                if ep == "/api/status":
                    st = json.loads(body)
                    print("    BOTS:", st.get("bots"))
                elif ep == "/api/tunnel_status":
                    print("    TUNNEL:", body.strip())
        except Exception as e:
            print(f"  {ep}: ERROR -> {e}")
