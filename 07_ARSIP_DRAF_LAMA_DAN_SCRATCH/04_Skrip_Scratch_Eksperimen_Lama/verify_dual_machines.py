# -*- coding: utf-8 -*-
import urllib.request, json

def verify(url, label):
    try:
        req = urllib.request.Request(f'{url}/api/models/registry', headers={'User-Agent': 'QuantLGB'})
        with urllib.request.urlopen(req, timeout=5) as r:
            d = json.loads(r.read().decode())
            pro_id = d.get('active_pro_model_id')
            m = next((x for x in d.get('models', []) if x.get('id') == pro_id), None)
            print(f"[{label}]")
            print(f"  - Active PRO Model ID: {pro_id}")
            print(f"  - Model Name         : {m.get('name') if m else 'N/A'}")
            print(f"  - Features Count     : {m.get('features_count') if m else 'N/A'}")
            print(f"  - Excel Ledger       : {m.get('excel_path') if m else 'N/A'}")
            print(f"  - Trades Count       : {m.get('total_trades') if m else 'N/A'}")
            print(f"  - Net PnL ($)        : {m.get('net_pnl_usd') if m else 'N/A'}")
            print(f"  - Status             : {m.get('status') if m else 'N/A'}")
    except Exception as e:
        print(f"[{label}] Error: {e}")

verify('http://127.0.0.1:5000', 'PC LOKAL')
verify('http://192.168.0.169:5000', 'LAPTOP SERVER (192.168.0.169)')

