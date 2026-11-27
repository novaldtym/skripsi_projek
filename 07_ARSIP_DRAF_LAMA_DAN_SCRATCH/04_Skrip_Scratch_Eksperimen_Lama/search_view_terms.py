for fn in ["static/app.js", "templates/index.html", "static/style.css"]:
    with open(fn, encoding="utf-8") as f:
        content = f.read()
    for term in ["view-models", "view-rekap"]:
        count = content.count(term)
        print(f"File {fn}: '{term}' appears {count} times")

