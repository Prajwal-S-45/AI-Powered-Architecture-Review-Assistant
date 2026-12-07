import re
from typing import List, Optional, Dict, Any
from app.models.schemas import (
    RequirementItem,
    ArchitectureTopology,
    ARXMLComponent,
    CodeFileAnalysis,
    FindingItem,
    TraceabilityLink,
)
from app.ai.embeddings import semantic_index


def _token_overlap(a: str, b: str) -> float:
    tokens_a = {t for t in re.findall(r"[a-z0-9]+", (a or "").lower()) if len(t) > 2}
    tokens_b = {t for t in re.findall(r"[a-z0-9]+", (b or "").lower()) if len(t) > 2}
    if not tokens_a or not tokens_b:
        return 0.0
    return len(tokens_a & tokens_b) / max(1, len(tokens_a))


def build_traceability_matrix(
    requirements: List[RequirementItem],
    arxml_components: List[ARXMLComponent],
    code_analyses: List[CodeFileAnalysis],
    architecture: Optional[ArchitectureTopology] = None,
    findings: Optional[List[FindingItem]] = None,
    raw_code_map: Optional[Dict[str, str]] = None,
) -> List[TraceabilityLink]:
    """
    Dynamically builds end-to-end traceability:
    Requirement -> Architecture Node -> ARXML Entity -> Source File & Function Symbol
    using TF-IDF semantic similarity, identifier matching, and analyzer findings.
    """
    matrix: List[TraceabilityLink] = []
    findings = findings or []
    raw_code_map = raw_code_map or {}

    arch_nodes = architecture.ecus if architecture else []
    arch_texts = [f"{n.name} {n.type} {n.trust_zone} {n.hardware or ''}" for n in arch_nodes]

    arxml_entries: List[Dict[str, str]] = []
    for comp in arxml_components or []:
        for rn in comp.runnables:
            arxml_entries.append({
                "label": f"{comp.short_name} -> {rn.name}",
                "text": f"{comp.short_name} {rn.name} {rn.symbol}",
                "symbol": rn.symbol,
            })
        for port in comp.ports:
            arxml_entries.append({
                "label": f"{comp.short_name} -> {port.get('name')} ({port.get('interface')})",
                "text": f"{comp.short_name} {port.get('name')} {port.get('interface')}",
                "symbol": "",
            })

    code_entries: List[Dict[str, str]] = []
    for ca in code_analyses or []:
        code_text = raw_code_map.get(ca.filename, "")
        if ca.functions:
            for fn in ca.functions:
                snippet = ""
                if code_text:
                    lines = code_text.splitlines()
                    snippet = "\n".join(lines[max(0, fn["start_line"] - 1): min(len(lines), fn["end_line"])])
                code_entries.append({
                    "filename": ca.filename,
                    "symbol": fn["name"],
                    "text": f"{ca.filename} {fn['name']} {snippet}",
                })
        else:
            code_entries.append({
                "filename": ca.filename,
                "symbol": ca.filename,
                "text": f"{ca.filename} {code_text[:2000]}",
            })

    for req in requirements:
        req_query = f"{req.id} {req.title} {req.category} {req.description}"

        # 1. Match Architecture Component
        best_arch: Optional[str] = None
        best_arch_score = 0.0
        if arch_texts:
            sims = semantic_index.compute_pair_similarity(req_query, arch_texts)
            for idx, node in enumerate(arch_nodes):
                score = sims[idx] + 0.35 * _token_overlap(req_query, arch_texts[idx])
                if score > best_arch_score:
                    best_arch_score = score
                    best_arch = node.name
        if best_arch_score < 0.08:
            best_arch = None

        # 2. Match ARXML Entity
        best_arxml: Optional[str] = None
        best_arxml_symbol = ""
        best_arxml_score = 0.0
        if arxml_entries:
            sims = semantic_index.compute_pair_similarity(req_query, [e["text"] for e in arxml_entries])
            for idx, entry in enumerate(arxml_entries):
                score = sims[idx] + 0.35 * _token_overlap(req_query, entry["text"])
                if score > best_arxml_score:
                    best_arxml_score = score
                    best_arxml = entry["label"]
                    best_arxml_symbol = entry["symbol"]
        if best_arxml_score < 0.08:
            best_arxml = None

        # 3. Match Source File & Function Symbol (also boost if req.id is mentioned in code comments or ARXML symbol matches)
        best_file: Optional[str] = None
        best_symbol: Optional[str] = None
        best_code_score = 0.0
        if code_entries:
            sims = semantic_index.compute_pair_similarity(req_query, [e["text"] for e in code_entries])
            for idx, entry in enumerate(code_entries):
                bonus = 0.45 if req.id.lower() in entry["text"].lower() else 0.0
                if best_arxml_symbol and best_arxml_symbol.lower() == entry["symbol"].lower():
                    bonus += 0.25
                score = sims[idx] + 0.35 * _token_overlap(req_query, entry["text"]) + bonus
                if score > best_code_score:
                    best_code_score = score
                    best_file = entry["filename"]
                    best_symbol = entry["symbol"]
        if best_code_score < 0.08:
            best_file = None
            best_symbol = None

        # 4. Evaluate Findings Linked to This Requirement or Matched Component
        related_findings = [
            f for f in findings
            if f.related_requirement == req.id
            or (best_file and f.affected_component.startswith(best_file))
            and any(k in f"{f.title} {f.category}".lower() for k in re.findall(r"[a-z]+", req.category.lower()))
        ]
        # Prefer exact req.id matches if any exist
        exact_findings = [f for f in findings if f.related_requirement == req.id]
        if exact_findings:
            related_findings = exact_findings

        crit_findings = [f for f in related_findings if f.severity == "Critical"]
        high_med_findings = [f for f in related_findings if f.severity in ("High", "Medium")]

        evidence_parts = []
        if best_arch:
            evidence_parts.append(f"Arch={best_arch}")
        if best_arxml:
            evidence_parts.append(f"ARXML={best_arxml}")
        if best_file:
            evidence_parts.append(f"Code={best_file}::{best_symbol}")

        # 5. Determine Compliance Status & Confidence
        if not best_file and not best_arxml and not related_findings:
            status = "UNCERTAIN"
            gap_reason = "Insufficient implementation or architecture evidence found in uploaded artifacts."
            confidence = round(max(0.45, min(0.78, 0.5 + best_arch_score)), 2)
        elif crit_findings:
            status = "NOT_IMPLEMENTED"
            gap_reason = "; ".join(f.title for f in crit_findings[:2])
            confidence = round(max(f.confidence for f in crit_findings), 2)
        elif not best_file:
            status = "NOT_IMPLEMENTED"
            gap_reason = "No matching source code implementation found for this requirement."
            confidence = 0.84
        elif high_med_findings:
            status = "PARTIALLY_IMPLEMENTED"
            gap_reason = "; ".join(f.title for f in high_med_findings[:2])
            confidence = round(sum(f.confidence for f in high_med_findings) / len(high_med_findings), 2)
        else:
            status = "IMPLEMENTED"
            gap_reason = None
            confidence = round(min(0.98, 0.72 + max(best_code_score, best_arxml_score) * 0.35), 2)

        matrix.append(
            TraceabilityLink(
                requirement_id=req.id,
                req_description=req.description,
                architecture_component=best_arch,
                arxml_entity=best_arxml,
                source_file=best_file,
                function_symbol=best_symbol,
                status=status,
                gap_reason=gap_reason,
                confidence=confidence,
                evidence=" | ".join(evidence_parts) if evidence_parts else "No artifact cross-links",
            )
        )

    return matrix
