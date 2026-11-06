import urllib.request, json

def check_trades(url, label):
    req = urllib.request.urlopen(url)
    trades = json.loads(req.read().decode('utf-8'))
    print(f"{label}: {len(trades)} trades")
    if trades:
        print(f"  First: #{trades[0].get('ticket')} - {trades[0].get('time_in')} - {trades[0].get('profit')}")
        print(f"  Last:  #{trades[-1].get('ticket')} - {trades[-1].get('time_in')} - {trades[-1].get('profit')}")

check_trades('http://127.0.0.1:5000/api/trades?model_id=SKRIPSI-65F-REALMACRO', 'SKRIPSI-65F-REALMACRO (Ref 14)')
check_trades('http://127.0.0.1:5000/api/trades?model_id=PRO-73F-REALMACRO', 'PRO-73F-REALMACRO (Ref 15)')
check_trades('http://127.0.0.1:5000/api/trades?model_id=SKRIPSI-65F-PATHDEP', 'SKRIPSI-65F-PATHDEP (Ref 12 Monolitik)')
check_trades('http://127.0.0.1:5000/api/trades?model_id=PRO-73F-GEOM-CHAMP', 'PRO-73F-GEOM-CHAMP (Ref 13 Monolitik)')
check_trades('http://127.0.0.1:5000/api/trades', 'Default Active Skripsi Trades')
check_trades('http://127.0.0.1:5000/api/trades?bot_filter=pro_only', 'Default Active PRO Trades')

