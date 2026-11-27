with open('Web_Dashboard_Server.py', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if "now_ts - float(t15_data.get" in l:
        for j in range(i-2, min(i+35, len(lines))):
            print(f"{j+1}: {lines[j]}", end="")
        break
