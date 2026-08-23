import uuid
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

# spaCy label → canonical entity type
_SPACY_TYPE_MAP = {
    "PERSON":   "PERSON",
    "ORG":      "ORGANIZATION",
    "GPE":      "LOCATION",      # geo-political entity
    "LOC":      "LOCATION",
    "PRODUCT":  "PRODUCT",
    "WORK_OF_ART": "CONCEPT",
    "LAW":      "CONCEPT",
    "EVENT":    "CONCEPT",
    "DATE":     "CONCEPT",
    "MONEY":    "CONCEPT",
    "PERCENT":  "CONCEPT",
    "NORP":     "ORGANIZATION",  # nationalities, religious groups, etc.
    "FAC":      "LOCATION",      # buildings, airports, etc.
}

# Minimum character length for an entity name to keep
_MIN_NAME_LEN = 2

def _load_nlp():
    """Load spaCy model once; fall back to None if unavailable."""
    try:
        import spacy
        return spacy.load("en_core_web_sm", disable=["parser", "lemmatizer"])
    except Exception as e:
        logger.warning(f"spaCy model unavailable, graph extraction will be empty: {e}")
        return None

_nlp = _load_nlp()


class SimpleGraphBuilder:
    """
    Entity and relationship extractor backed by spaCy NER (en_core_web_sm).
    Extracts PERSON, ORG, GPE, LOC, PRODUCT, EVENT, DATE, MONEY, etc.
    Co-occurrence edges connect entities found in the same chunk.
    Falls back to empty result if spaCy is unavailable.
    """

    def extract(
        self,
        document_id: str,
        chunks: List[str],
        chunk_metadata: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        if _nlp is None:
            return {"entities": [], "relationships": []}

        entities: Dict[str, Dict] = {}
        relationships: List[Dict] = []

        for idx, text in enumerate(chunks):
            chunk_id = chunk_metadata[idx].get("chunk_id", str(uuid.uuid4()))
            chunk_ent_ids: List[str] = []

            doc = _nlp(text[:100_000])  # spaCy hard limit guard

            for ent in doc.ents:
                name = ent.text.strip()
                if len(name) < _MIN_NAME_LEN:
                    continue

                entity_type = _SPACY_TYPE_MAP.get(ent.label_, "CONCEPT")
                ent_id = f"ent_{hash(name.lower())}"

                if ent_id not in entities:
                    entities[ent_id] = {
                        "id": ent_id,
                        "document_id": document_id,
                        "name": name,
                        "canonical_name": name.lower(),
                        "type": entity_type,
                        "confidence": round(0.70 + 0.25 * (ent.label_ in ("PERSON", "ORG", "GPE")), 2),
                        "source_chunk_id": chunk_id,
                    }

                chunk_ent_ids.append(ent_id)

            # Co-occurrence edges between distinct entities in the same chunk
            unique_ids = list(dict.fromkeys(chunk_ent_ids))  # preserve order, dedupe
            for i in range(len(unique_ids)):
                for j in range(i + 1, len(unique_ids)):
                    rel_id = f"rel_{hash(unique_ids[i] + unique_ids[j])}"
                    relationships.append({
                        "id": rel_id,
                        "source_entity_id": unique_ids[i],
                        "target_entity_id": unique_ids[j],
                        "type": "CO_OCCURS_WITH",
                        "confidence": 0.75,
                        "source_chunk_id": chunk_id,
                    })

        logger.info(
            f"Graph extraction: {len(entities)} entities, {len(relationships)} relationships"
        )
        return {
            "entities": list(entities.values()),
            "relationships": relationships,
        }

