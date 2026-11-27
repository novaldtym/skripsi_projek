with open('templates/index.html', encoding='utf-8') as f:
    text = f.read()

import re
srcs = re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', text)
print('Script sources:', srcs)
