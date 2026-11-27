with open("templates/index.html", encoding="utf-8") as f:
    lines = f.readlines()

view_models_lines = lines[1465:1850]
print(f"Total lines in view-models: {len(view_models_lines)}")
# Check for any style="display: none" or visibility or inline styles
for idx, l in enumerate(view_models_lines):
    if "display: none" in l or "opacity: 0" in l or "hidden" in l:
        print(f"Line {1466+idx}: {l.strip()[:100]}")

