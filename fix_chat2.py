with open('pdf/routes/v1.py', 'r', encoding='utf-8') as f:
    content = f.read()

bad = '''        for rel in all_rels:
            # Simple keyword matching for GraphRAG
            if any(w in rel.source_entity.lower() or w in rel.target_entity.lower() for w in query_words):
                graph_rels.append(f"{rel.source_entity} -> {rel.type} -> {rel.target_entity}")'''

good = '''        ent_map = {e.id: e.name for e in entities}
        for rel in all_rels:
            # Simple keyword matching for GraphRAG
            src_name = ent_map.get(rel.source_entity_id, "")
            tgt_name = ent_map.get(rel.target_entity_id, "")
            if any(w in src_name.lower() or w in tgt_name.lower() for w in query_words):
                graph_rels.append(f"{src_name} -> {rel.type} -> {tgt_name}")'''

content = content.replace(bad, good)
with open('pdf/routes/v1.py', 'w', encoding='utf-8') as f:
    f.write(content)
