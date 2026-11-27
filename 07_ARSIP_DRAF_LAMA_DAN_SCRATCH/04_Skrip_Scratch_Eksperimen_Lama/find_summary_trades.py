with open('Web_Dashboard_Server.py', encoding='utf-8') as f:
    text = f.read()

lines = text.split('\n')
for i, l in enumerate(lines):
    if 'total_trades' in l or 'win_trades' in l or 'pro_net_profit' in l or 'pro_current_balance' in l:
        print(f"{i+1}: {l.strip()[:120]}")
