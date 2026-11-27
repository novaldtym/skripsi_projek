for fn in ["static/app.js", "templates/index.html"]:
    with open(fn, encoding="utf-8") as f:
        content = f.read()
    import re
    matches = [m.start() for m in re.finditer(r"applyPresentationMode", content)]
    print(f"File {fn}: {len(matches)} matches")
    for m in matches:
        print(content[max(0, m-50):min(len(content), m+150)])
        print("-" * 30)

