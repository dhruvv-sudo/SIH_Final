import re

with open('pdf/routes/v1.py', 'r', encoding='utf-8') as f:
    content = f.read()

bad = 'all_rels = db.query(RelationshipDB).filter(RelationshipDB.document_id.in_(req.document_ids)).all()'
good = '''entities = db.query(EntityDB).filter(EntityDB.document_id.in_(req.document_ids)).all()
        ent_ids = [e.id for e in entities]
        all_rels = db.query(RelationshipDB).filter(
            RelationshipDB.source_entity_id.in_(ent_ids) | RelationshipDB.target_entity_id.in_(ent_ids)
        ).all()'''

if bad in content:
    content = content.replace(bad, good)
    with open('pdf/routes/v1.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Fixed GraphRAG bug")
else:
    print("Code not found")
