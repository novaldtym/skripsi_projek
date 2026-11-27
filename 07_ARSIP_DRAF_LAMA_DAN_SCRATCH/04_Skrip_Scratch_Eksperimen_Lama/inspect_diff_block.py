import subprocess

res = subprocess.run(["git", "diff", "-U10", "templates/index.html"], capture_output=True, text=True)
diff_text = res.stdout

for block in diff_text.split("@@"):
    if "PAGE 7" in block or "view-models" in block or "view-rekap" in block:
        print("@@" + block[:1500])
        print("="*60)

