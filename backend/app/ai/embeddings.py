import json
import math
import re
from collections import Counter
from typing import List, Dict, Any, Tuple

from app.config import settings
from app.database import db_manager

_STOPWORDS = {
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "were",
    "will", "shall", "must", "into", "across", "using", "not", "can", "all",
}


def _tokenize_identifier(text: str) -> List[str]:
    """Splits camelCase, snake_case, and identifiers into normalized unigrams and bigrams."""
    expanded = re.sub(r"([a-z])([A-Z])", r"\1 \2", text or "")
    expanded = expanded.replace("_", " ").replace("-", " ").replace("/", " ")
    raw_tokens = re.findall(r"[a-z0-9]+", f"{text or ''} {expanded}".lower())
    unigrams = [t for t in raw_tokens if len(t) > 1 and t not in _STOPWORDS]
    bigrams = [f"{unigrams[i]}_{unigrams[i + 1]}" for i in range(len(unigrams) - 1)]
    return unigrams + bigrams


def _tfidf_cosine_scores(query: str, documents: List[str]) -> List[float]:
    if not documents or not (query or "").strip():
        return [0.0] * len(documents)

    doc_tokens = [_tokenize_identifier(d) for d in documents]
    q_tokens = _tokenize_identifier(query)
    if not q_tokens:
        return [0.0] * len(documents)

    n_docs = len(doc_tokens) + 1
    df: Counter = Counter()
    for toks in doc_tokens + [q_tokens]:
        df.update(set(toks))

    def build_vec(toks: List[str]) -> Dict[str, float]:
        tf = Counter(toks)
        vec: Dict[str, float] = {}
        for term, count in tf.items():
            idf = math.log((1 + n_docs) / (1 + df[term])) + 1.0
            vec[term] = (1.0 + math.log(count)) * idf
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {k: v / norm for k, v in vec.items()}

    q_vec = build_vec(q_tokens)
    scores: List[float] = []
    for toks in doc_tokens:
        if not toks:
            scores.append(0.0)
            continue
        d_vec = build_vec(toks)
        sim = sum(q_vec[k] * d_vec[k] for k in q_vec if k in d_vec)
        scores.append(float(sim))
    return scores


class SemanticIndexService:
    """
    Hybrid Embedding & Vector Retrieval Service.
    Uses Amazon Bedrock Titan Embeddings when AWS credentials are active and a fast
    TF-IDF cosine similarity vector engine locally for zero-dependency offline RAG.
    """

    def __init__(self):
        self.embed_model_id = settings.bedrock_embed_model_id
        self._bedrock_client = None
        try:
            import boto3
            from botocore.config import Config
            session = boto3.Session(region_name=settings.aws_region)
            if session.get_credentials() is not None:
                self._bedrock_client = session.client(
                    "bedrock-runtime",
                    config=Config(connect_timeout=2, read_timeout=10, retries={"max_attempts": 1}),
                )
        except Exception:
            self._bedrock_client = None

    def _bedrock_embed(self, text: str) -> List[float] | None:
        if not self._bedrock_client:
            return None
        try:
            body = json.dumps({"inputText": text[:4000]})
            resp = self._bedrock_client.invoke_model(modelId=self.embed_model_id, body=body)
            payload = json.loads(resp["body"].read())
            return payload.get("embedding")
        except Exception:
            return None

    def index_project_artifacts(
        self,
        project_id: str,
        requirements: List[Any],
        architecture: Any,
        arxml_components: List[Any],
        code_files: List[Dict[str, Any]],
        findings: List[Any],
    ) -> List[Dict[str, Any]]:
        chunks: List[Dict[str, Any]] = []

        for r in requirements or []:
            r_dict = r.model_dump() if hasattr(r, "model_dump") else dict(r)
            chunks.append({
                "id": f"{project_id}:req:{r_dict['id']}",
                "artifact_type": "requirement",
                "source_ref": r_dict["id"],
                "chunk_text": f"{r_dict['id']} {r_dict['title']} ({r_dict['category']}, {r_dict['priority']}): {r_dict['description']} Constraints: {json.dumps(r_dict.get('constraints', {}))}",
            })

        if architecture:
            arch_dict = architecture.model_dump() if hasattr(architecture, "model_dump") else dict(architecture)
            for ecu in arch_dict.get("ecus", []):
                chunks.append({
                    "id": f"{project_id}:arch:{ecu['id']}",
                    "artifact_type": "architecture",
                    "source_ref": ecu["name"],
                    "chunk_text": f"Architecture Component {ecu['name']} ({ecu['type']}), trust_zone={ecu['trust_zone']}, criticality={ecu['criticality']}, hardware={ecu.get('hardware')}",
                })

        for comp in arxml_components or []:
            c_dict = comp.model_dump() if hasattr(comp, "model_dump") else dict(comp)
            runnable_names = ", ".join(rn["name"] + " -> " + rn["symbol"] for rn in c_dict.get("runnables", []))
            port_names = ", ".join(p["name"] + " (" + p.get("interface", "") + ")" for p in c_dict.get("ports", []))
            chunks.append({
                "id": f"{project_id}:arxml:{c_dict['short_name']}",
                "artifact_type": "arxml",
                "source_ref": c_dict["short_name"],
                "chunk_text": f"ARXML SWC {c_dict['short_name']} ({c_dict['component_type']}). Runnables: {runnable_names}. Ports: {port_names}",
            })

        for cf in code_files or []:
            fname = cf["filename"]
            content = cf.get("content", "")
            chunks.append({
                "id": f"{project_id}:code:{fname}",
                "artifact_type": "code",
                "source_ref": fname,
                "chunk_text": f"Source File {fname}:\n{content[:2500]}",
            })

        for f in findings or []:
            f_dict = f.model_dump() if hasattr(f, "model_dump") else dict(f)
            chunks.append({
                "id": f"{project_id}:finding:{f_dict['id']}:{f_dict['affected_component']}",
                "artifact_type": "finding",
                "source_ref": f_dict["id"],
                "chunk_text": f"[{f_dict['severity']}] {f_dict['id']} {f_dict['title']} in {f_dict['affected_component']}: {f_dict['description']} Evidence: {f_dict['evidence']} Recommendation: {f_dict['recommendation']}",
            })

        db_manager.replace_embedding_chunks(project_id, chunks)
        return chunks

    def retrieve_relevant_chunks(self, project_id: str, query: str, top_k: int = 6) -> List[Dict[str, Any]]:
        chunks = db_manager.get_embedding_chunks(project_id)
        if not chunks:
            return []

        sims = _tfidf_cosine_scores(query, [c["chunk_text"] for c in chunks])
        scored: List[Tuple[float, Dict[str, Any]]] = [(sims[i], chunks[i]) for i in range(len(chunks))]
        scored.sort(key=lambda x: x[0], reverse=True)

        return [
            {
                "artifact_type": chunk["artifact_type"],
                "source_ref": chunk["source_ref"],
                "score": round(score, 3),
                "text": chunk["chunk_text"][:500],
            }
            for score, chunk in scored[:top_k]
        ]

    @staticmethod
    def compute_pair_similarity(query: str, candidates: List[str]) -> List[float]:
        return _tfidf_cosine_scores(query, candidates)


semantic_index = SemanticIndexService()
