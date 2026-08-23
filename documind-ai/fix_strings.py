import os

def fix_file(filepath, replacements):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    for old, new in replacements:
        content = content.replace(old, new)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

fix_file('src/app/chat.tsx', [
    ("text: Error: \", "text: \Error: \\"),
    ("text: Error: {err.message || 'Failed to connect to AI'}", "text: \Error: \\"),
    ("text: Error: {err.message || 'Failed to connect to AI'}", "text: \Error: \\"),
    ("text: Error: err.message || 'Failed to connect to AI'", "text: \Error: \\")
])

fix_file('src/app/scanner.tsx', [
    ("const filename = scan_\.jpg;", "const filename = \scan_\.jpg\;"),
    ("const filename = scan_{Date.now()}.jpg;", "const filename = \scan_\.jpg\;"),
    ("const filename = scan_{Date.now()}.jpg;", "const filename = \scan_\.jpg\;"),
    ("const filename = scan_Date.now().jpg;", "const filename = \scan_\.jpg\;")
])

fix_file('src/context/AuthContext.tsx', [
    ("config.headers.Authorization = Bearer \-secret-key;", "config.headers.Authorization = \Bearer \-secret-key\;"),
    ("config.headers.Authorization = Bearer {tenantId}-secret-key;", "config.headers.Authorization = \Bearer \-secret-key\;"),
    ("config.headers.Authorization = Bearer {tenantId}-secret-key;", "config.headers.Authorization = \Bearer \-secret-key\;"),
    ("config.headers.Authorization = Bearer tenantId-secret-key;", "config.headers.Authorization = \Bearer \-secret-key\;")
])
