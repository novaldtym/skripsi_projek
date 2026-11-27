with open("templates/index.html", encoding="utf-8") as f:
    html = f.read()

# Let's inspect line 225 where main-scroll-area begins
lines = html.splitlines()
print(f"Total lines: {len(lines)}")

# Let's check opening and closing tags between line 225 and line 1500
div_depth = 0
section_depth = 0
for i, l in enumerate(lines[:1600]):
    open_divs = l.count("<div")
    close_divs = l.count("</div")
    open_sec = l.count("<section")
    close_sec = l.count("</section")
    
    div_depth += open_divs - close_divs
    section_depth += open_sec - close_sec
    
    if "id=\"view-" in l or "id=\"main-scroll-area\"" in l:
        print(f"Line {i+1} (div_depth={div_depth}, sec_depth={section_depth}): {l.strip()[:80]}")

