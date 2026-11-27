import sys, os, json
sys.path.insert(0, os.path.abspath('.'))
from Web_Dashboard_Server import app

with app.test_client() as c:
    resp = c.get('/api/summary')
    data = json.loads(resp.data.decode('utf-8'))
    print("=== SUMMARY LOKAL SETELAH FIX ===")
    print("pro_current_balance:", data.get("pro_current_balance"))
    print("pro_net_profit:", data.get("pro_net_profit"))
    print("pro_trades:", data.get("pro_trades"))
    print("pro_wins:", data.get("pro_wins"))
    print("pro_losses:", data.get("pro_losses"))
    print("current_balance:", data.get("current_balance"))
    print("total_trades:", data.get("total_trades"))
