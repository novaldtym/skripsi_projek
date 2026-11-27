import urllib.request, json

def query(url):
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            return json.loads(resp.read().decode('utf-8'))
    except Exception as e:
        return {'error': str(e)}

trades = query('http://192.168.0.169:5000/api/trades?bot_filter=pro_only')
journey = query('http://192.168.0.169:5000/api/portfolio/journey?bot=pro')
registry = query('http://192.168.0.169:5000/api/models/registry')

print('--- TRADES PRO (count:', len(trades) if isinstance(trades, list) else trades, ') ---')
if isinstance(trades, list):
    for i, t in enumerate(trades[:15]):
        print(f"#{i+1} Ticket: {t.get('ticket')}, Time: {t.get('time_in')}, PnL: {t.get('profit')}, Status: {t.get('status')}, Alasan: {t.get('alasan')}")

print('\n--- JOURNEY PRO ---')
if isinstance(journey, dict):
    print('Summary:', journey.get('summary'))
    print('Curve length:', len(journey.get('curve', [])))

print('\n--- REGISTRY PRO MODEL ---')
if isinstance(registry, dict):
    for m in registry.get('models', []):
        if 'V23' in m.get('id', ''):
            print('V23:', m.get('id'), 'trades:', m.get('total_trades'), 'balance:', m.get('current_balance'))

