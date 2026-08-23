import re

with open('pdf/routes/v1.py', 'r', encoding='utf-8') as f:
    content = f.read()

bad_block = '''        for rel in all_rels:
            # Simple keyword matching for GraphRAG
            if any(w in rel.source_entity.lower() or w in rel.target_entity.lower() for w in query_words):
                graph_rels.append(rel)
        if graph_rels:
            graph_text = "\\n".join([f"- {r.source_entity} {r.relationship_type} {r.target_entity}" for r in graph_rels[:20]])
            context_block += "\\n\\nKnowledge Graph Facts:\\n" + graph_text'''

good_block = '''        ent_map = {e.id: e.name for e in entities}
        for rel in all_rels:
            # Simple keyword matching for GraphRAG
            src_name = ent_map.get(rel.source_entity_id, "")
            tgt_name = ent_map.get(rel.target_entity_id, "")
            if any(w in src_name.lower() or w in tgt_name.lower() for w in query_words):
                graph_rels.append(f"- {src_name} {rel.type} {tgt_name}")
        if graph_rels:
            graph_text = "\\n".join(graph_rels[:20])
            context_block += "\\n\\nKnowledge Graph Facts:\\n" + graph_text'''

if bad_block in content:
    content = content.replace(bad_block, good_block)
    with open('pdf/routes/v1.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Fixed properly")
else:
    print("Not found")
