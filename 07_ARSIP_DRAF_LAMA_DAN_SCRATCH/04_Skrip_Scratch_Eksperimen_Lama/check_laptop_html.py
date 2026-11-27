import urllib.request
try:
    with urllib.request.urlopen('http://192.168.0.169:5000/', timeout=5) as resp:
        html = resp.read().decode('utf-8')
        print('HTML length:', len(html))
        print('Has view-models:', 'id="view-models"' in html)
        print('Has view-rekap:', 'id="view-rekap"' in html)
        print('Cache bust in script:', [line for line in html.splitlines() if 'app.js' in line])
except Exception as e:
    print('Error:', e)

