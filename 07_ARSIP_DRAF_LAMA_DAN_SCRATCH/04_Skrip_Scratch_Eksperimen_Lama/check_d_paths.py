import re

files = [
    'Web_Dashboard_Server.py',
    'Supervisor_Trading_Bot.py',
    'Eksekusi_Otomatis_Trading_Bot.py',
    'Eksekusi_Otomatis_Trading_Bot_M15_PRO.py',
    'Desktop_App_Modern.py'
]

for fname in files:
    with open(fname, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    matches = re.findall(r'[dD]:[\\/][^\"\'\s,;)]+', content)
    unique_matches = set(matches)
    if unique_matches:
        print(f'{fname}: found {len(unique_matches)} hardcoded D: paths:')
        for m in sorted(unique_matches):
            print('  ', m)
    else:
        print(f'{fname}: Clean! No hardcoded D: paths.')

