import urllib.request, json

def test(url):
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            return True, data
    except Exception as e:
        return False, str(e)

ok1, status = test('http://192.168.0.169:5000/api/status')
print('Status OK:', ok1, 'Bots:', status.get('bots') if ok1 else status)

ok2, trades = test('http://192.168.0.169:5000/api/trades?bot_filter=all_unified')
if ok2:
    print('Trades OK:', ok2, 'Count:', len(trades))
    trailing = [t for t in trades if 'Trailing' in str(t.get('alasan', '')) or t.get('profit') in [0.4, 2.0, 4.0]]
    print('Trailing in trades:', len(trailing))
else:
    print('Trades error:', trades)

ok3, journey = test('http://192.168.0.169:5000/api/portfolio/journey?bot=pro')
if ok3:
    print('PRO Journey OK:', ok3, 'Total trades:', journey.get('summary', {}).get('total_trades'))
    curve = journey.get('curve', [])
    print('Curve points:', len(curve))
else:
    print('PRO Journey error:', journey)

