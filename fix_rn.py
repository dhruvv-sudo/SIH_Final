with open('documind-ai/src/api/compare.ts', 'r') as f:
    t = f.read()
t = t.replace('document_ids: [docId1, docId2]', 'document_a_id: docId1, document_b_id: docId2')
with open('documind-ai/src/api/compare.ts', 'w') as f: f.write(t)
