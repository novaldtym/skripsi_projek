for fn in ["static/app.js", "templates/index.html"]:
    with open(fn, encoding="utf-8") as f:
        content = f.read()
    import re
    matches = [m.start() for m in re.finditer(r"\.style\.display", content)]
    print(f"File {fn}: {len(matches)} matches for style.display")
    for m in matches:
        print(content[max(0, m-40):min(len(content), m+100)])
        print("-" * 30)

