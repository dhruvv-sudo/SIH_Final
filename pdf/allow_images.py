import re

with open('pdf/routes/v1.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Add image types to ALLOWED_MIME_TYPES
if 'image/jpeg' not in content:
    content = content.replace(
        '"application/pdf",',
        '"application/pdf",\n    "image/jpeg",\n    "image/png",'
    )
    with open('pdf/routes/v1.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Added image types to ALLOWED_MIME_TYPES")
else:
    print("Already added")
