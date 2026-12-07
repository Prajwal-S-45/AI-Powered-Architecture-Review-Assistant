import os
import json
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple

from app.database import db_manager
from app.services.s3_service import storage_service
from app.parsers.requirement_parser import extract_requirements_text, parse_requirements_text
from app.parsers.arxml_parser import parse_arxml_content
from app.parsers.diagram_parser import parse_architecture_diagram
from app.analyzers.code_analyzer import analyze_source_code
from app.analyzers.security_scalability import analyze_architecture_topology
from app.traceability.traceability_engine import build_traceability_matrix
from app.ai.embeddings import semantic_index
from app.models.schemas import ArchitectureTopology

SAMPLE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "sample-data"))


def _read_file_bytes(path: str, default: bytes = b"") -> bytes:
    if not os.path.exists(path):
        return default
    with open(path, "rb") as f:
        return f.read()


def _read_file_text(path: str, default: str = "") -> str:
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def load_sample_raw_artifacts() -> Dict[str, Any]:
    req_path = os.path.join(SAMPLE_DIR, "requirements.md")
    arxml_path = os.path.join(SAMPLE_DIR, "brake_system.arxml")
    c_code_path = os.path.join(SAMPLE_DIR, "BrakeController.c")
    py_code_path = os.path.join(SAMPLE_DIR, "SecurityGateway.py")
    arch_path = os.path.join(SAMPLE_DIR, "architecture.json")

    return {
        "req_filename": "requirements.md",
        "req_bytes": _read_file_bytes(req_path),
        "arxml_filename": "brake_system.arxml",
        "arxml_bytes": _read_file_bytes(arxml_path),
        "code_files": [
            ("BrakeController.c", _read_file_text(c_code_path)),
            ("SecurityGateway.py", _read_file_text(py_code_path)),
        ],
        "arch_filename": "architecture.json",
        "arch_bytes": _read_file_bytes(arch_path, default=b"{}"),
    }


def compute_health_score(findings: List[Any]) -> int:
    penalty = 0
    for f in findings:
        sev = f.severity if hasattr(f, "severity") else f.get("severity", "Low")
        if sev == "Critical":
            penalty += 18
        elif sev == "High":
            penalty += 9
        elif sev == "Medium":
            penalty += 4
        else:
            penalty += 1
    return max(10, min(100, 100 - penalty))


def run_full_analysis_pipeline(
    project_id: str,
    project_name: str,
    req_filename: Optional[str] = None,
    req_bytes: Optional[bytes] = None,
    arch_filename: Optional[str] = None,
    arch_bytes: Optional[bytes] = None,
    arxml_filename: Optional[str] = None,
    arxml_bytes: Optional[bytes] = None,
    code_inputs: Optional[List[Tuple[str, str]]] = None,
    domain: str = "Automotive / Software Architecture",
    store_artifacts: bool = True,
) -> Dict[str, Any]:
    """
    Executes the complete cross-artifact review pipeline:
    Parse -> Static/Graph Analyze -> Dynamic Traceability -> Semantic Index -> Persist.
    """
    analysis_id = f"run-{uuid.uuid4().hex[:10]}"
    db_manager.save_analysis_run(analysis_id, project_id, "RUNNING", "PARSING_ARTIFACTS")

    if store_artifacts:
        if req_bytes and req_filename:
            uri = storage_service.store_artifact(project_id, "requirements", req_filename, req_bytes)
            db_manager.save_artifact(uuid.uuid4().hex[:12], project_id, "requirements", req_filename, uri, req_bytes.decode("utf-8", errors="ignore"))
        if arch_bytes and arch_filename:
            uri = storage_service.store_artifact(project_id, "architecture", arch_filename, arch_bytes)
            db_manager.save_artifact(uuid.uuid4().hex[:12], project_id, "architecture", arch_filename, uri, arch_bytes.decode("utf-8", errors="ignore"))
        if arxml_bytes and arxml_filename:
            uri = storage_service.store_artifact(project_id, "arxml", arxml_filename, arxml_bytes)
            db_manager.save_artifact(uuid.uuid4().hex[:12], project_id, "arxml", arxml_filename, uri, arxml_bytes.decode("utf-8", errors="ignore"))
        for fname, code_txt in (code_inputs or []):
            uri = storage_service.store_artifact(project_id, "source-code", fname, code_txt.encode("utf-8"))
            db_manager.save_artifact(uuid.uuid4().hex[:12], project_id, "code", fname, uri, code_txt)

    req_text = extract_requirements_text(req_filename or "requirements.md", req_bytes or b"") if req_bytes else ""
    requirements = parse_requirements_text(req_text, source_file=req_filename)

    arxml_text = arxml_bytes.decode("utf-8", errors="ignore") if arxml_bytes else ""
    arxml_components = parse_arxml_content(arxml_text) if arxml_text else []

    if arch_bytes:
        topology = parse_architecture_diagram(arch_filename or "architecture.json", arch_bytes)
    else:
        topology = ArchitectureTopology(system_name=f"{project_name} Architecture", version="1.0.0", ecus=[], connections=[])

    db_manager.save_analysis_run(analysis_id, project_id, "RUNNING", "STATIC_AND_GRAPH_ANALYSIS")

    code_analyses = []
    code_files_payload = []
    raw_code_map: Dict[str, str] = {}
    for fname, code_txt in (code_inputs or []):
        raw_code_map[fname] = code_txt
        analysis = analyze_source_code(fname, code_txt, requirements=requirements)
        code_analyses.append(analysis)
        code_files_payload.append({
            "filename": fname,
            "content": code_txt,
            "analysis": analysis.model_dump(),
        })

    arch_findings = analyze_architecture_topology(topology, requirements=requirements)

    all_findings = []
    for ca in code_analyses:
        all_findings.extend(ca.findings)
    all_findings.extend(arch_findings)

    db_manager.save_analysis_run(analysis_id, project_id, "RUNNING", "TRACEABILITY_AND_EMBEDDINGS")

    matrix = build_traceability_matrix(
        requirements=requirements,
        arxml_components=arxml_components,
        code_analyses=code_analyses,
        architecture=topology,
        findings=all_findings,
        raw_code_map=raw_code_map,
    )

    health_score = compute_health_score(all_findings)
    created_at = datetime.now(timezone.utc).isoformat()

    result_payload = {
        "project_id": project_id,
        "analysis_id": analysis_id,
        "project_name": project_name,
        "domain": domain,
        "created_at": created_at,
        "health_score": health_score,
        "requirements": [r.model_dump() for r in requirements],
        "architecture": topology.model_dump(by_alias=True),
        "arxml_components": [c.model_dump() for c in arxml_components],
        "code_files": code_files_payload,
        "findings": [f.model_dump() for f in all_findings],
        "traceability_matrix": [t.model_dump() for t in matrix],
        "raw_files": {
            "requirements_md": req_text,
            "brake_system_arxml": arxml_text,
        },
    }

    semantic_index.index_project_artifacts(
        project_id=project_id,
        requirements=requirements,
        architecture=topology,
        arxml_components=arxml_components,
        code_files=code_files_payload,
        findings=all_findings,
    )

    db_manager.upsert_project_analysis(project_id, project_name, result_payload, domain=domain)
    db_manager.save_analysis_run(
        analysis_id,
        project_id,
        "COMPLETED",
        "DONE",
        result_payload={"health_score": health_score, "findings_count": len(all_findings), "requirements_count": len(requirements)},
        completed=True,
    )
    return result_payload
