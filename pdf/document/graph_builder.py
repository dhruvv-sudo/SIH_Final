import re
import uuid
from typing import List, Dict, Any

class SimpleGraphBuilder:
    """
    A lightweight entity and relationship extractor.
    In a full production environment, this would use LLMs or fine-tuned NER models (e.g. spacy, GLiNER)
    and Graphiti.
    For this phase, we use heuristics to extract proper noun phrases and co-occurrence edges.
    """
    
    def extract(self, document_id: str, chunks: List[str], chunk_metadata: List[Dict[str, Any]]) -> Dict[str, Any]:
        entities = {}
        relationships = []
        
        for idx, text in enumerate(chunks):
            chunk_id = chunk_metadata[idx].get("chunk_id", str(uuid.uuid4()))
            
            # Find capitalized phrases (2-4 words)
            pattern = r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})\b'
            matches = re.findall(pattern, text)
            
            chunk_entities = []
            
            for m in matches:
                name = m.strip()
                # Exclude common sentence starters that aren't real entities
                if name.lower() in ["the", "this", "that"]: continue
                
                # Determine pseudo-type
                type_ = "CONCEPT"
                if "Inc" in name or "Corp" in name or "LLC" in name:
                    type_ = "ORGANIZATION"
                elif "John" in name or "Dr." in name or "Mr." in name:
                    type_ = "PERSON"
                    
                ent_id = f"ent_{hash(name.lower())}"
                
                if ent_id not in entities:
                    entities[ent_id] = {
                        "id": ent_id,
                        "document_id": document_id,
                        "name": name,
                        "canonical_name": name.lower(),
                        "type": type_,
                        "confidence": 0.85,
                        "source_chunk_id": chunk_id
                    }
                
                chunk_entities.append(ent_id)
                
            # Create co-occurrence relationships for entities in the same chunk
            unique_ents = list(set(chunk_entities))
            for i in range(len(unique_ents)):
                for j in range(i + 1, len(unique_ents)):
                    rel_id = f"rel_{hash(unique_ents[i] + unique_ents[j])}"
                    relationships.append({
                        "id": rel_id,
                        "source_entity_id": unique_ents[i],
                        "target_entity_id": unique_ents[j],
                        "type": "CO_OCCURS_WITH",
                        "confidence": 0.75,
                        "source_chunk_id": chunk_id
                    })
                    
        return {
            "entities": list(entities.values()),
            "relationships": relationships
        }
