with open('pdf/integration_test.py', 'r') as f:
    t = f.read()
t = t.replace('\"document_ids\": [doc1, doc2]', '\"document_a_id\": doc1, \"document_b_id\": doc2')
with open('pdf/integration_test.py', 'w') as f: f.write(t)
