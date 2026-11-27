from html.parser import HTMLParser

class TagChecker(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.errors = []
        self.self_closing = {'img', 'br', 'hr', 'input', 'meta', 'link', 'polyline', 'line', 'rect', 'path', 'circle', 'polygon'}

    def handle_starttag(self, tag, attrs):
        if tag not in self.self_closing:
            self.stack.append((tag, self.getpos()))

    def handle_endtag(self, tag):
        if tag in self.self_closing:
            return
        if not self.stack:
            self.errors.append(f"Unexpected closing tag </{tag}> at line {self.getpos()[0]}")
            return
        last_tag, pos = self.stack.pop()
        if last_tag != tag:
            self.errors.append(f"Mismatched tag: expected </{last_tag}> (opened at line {pos[0]}), got </{tag}> at line {self.getpos()[0]}")

with open("templates/index.html", encoding="utf-8") as f:
    content = f.read()

parser = TagChecker()
parser.feed(content)

print(f"Total errors: {len(parser.errors)}")
for err in parser.errors[:20]:
    print(err)
if parser.stack:
    print(f"Unclosed tags ({len(parser.stack)}):")
    for tag, pos in parser.stack[-10:]:
        print(f"<{tag}> opened at line {pos[0]}")

