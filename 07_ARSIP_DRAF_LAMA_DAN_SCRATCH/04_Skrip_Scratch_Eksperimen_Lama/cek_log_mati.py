import subprocess, json, datetime

ps_script = """
Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=(Get-Date '2026-10-26 05:00:00')} |
Select-Object TimeCreated, ProviderName, Id, LevelDisplayName, Message |
ConvertTo-Json -Depth 2
"""
with open('scratch/temp_event2.ps1', 'w', encoding='utf-8') as f:
    f.write(ps_script)

res = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'scratch/temp_event2.ps1'], capture_output=True, text=True, errors='ignore')

events = json.loads(res.stdout)
if isinstance(events, dict):
    events = [events]

def parse_ms(tc):
    if '/Date(' in tc:
        ms = int(tc.split('(')[1].split(')')[0])
        return datetime.datetime.fromtimestamp(ms / 1000.0)
    return tc

parsed = []
for ev in events:
    t = parse_ms(ev.get('TimeCreated', ''))
    parsed.append((t, ev))

parsed.sort(key=lambda x: x[0])

print(f"Total events from 05:00: {len(parsed)}")
for t, ev in parsed:
    id_ = ev.get('Id')
    prov = ev.get('ProviderName')
    msg = (ev.get('Message') or '').replace('\r', '').replace('\n', ' ')
    if id_ in [41, 42, 107, 109, 1, 12, 13, 6005, 6006, 6008, 1074, 506, 507, 7001, 7002, 16] or 'power' in prov.lower() or 'eventlog' in prov.lower():
        time_str = t.strftime("%Y-%m-%d %H:%M:%S") if isinstance(t, datetime.datetime) else str(t)
        print(f"{time_str} | ID:{id_:<4} | Prov:{prov:<35} | {msg[:100]}")
