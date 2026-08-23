with open('pdf/main.py', 'r') as f:
    t = f.read()
t = t.replace('allow_headers=[\"Authorization\", \"Content-Type\", \"Accept\"]', 'allow_headers=[\"Authorization\", \"Content-Type\", \"Accept\", \"X-Tenant-ID\"]')
with open('pdf/main.py', 'w') as f: f.write(t)
