import os
import uuid
import zipfile
import io
from typing import List, Optional, Tuple
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse

from app.config import settings
from app.database import db_manager
from app.models.schemas import ProjectCreate
from app.services.s3_service import storage_service
from app.services.project_service import (
    load_sample_raw_artifacts,
    run_full_analysis_pipeline,
)
from app.ai.bedrock_provider import BedrockAIProvider
from app.ai.embeddings import semantic_index
from app.ai.self_architecture_reviewer import review_own_aws_architecture

app = FastAPI(
    title=settings.app_name,
    description="Cross-artifact architecture review API: Requirements, Architecture Diagrams, AUTOSAR ARXML, Static Code Analysis, Semantic Traceability & Amazon Bedrock RAG.",
    version=settings.version,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

bedrock_provider = BedrockAIProvider()


def _extract_code_uploads(files: List[UploadFile], raw_bytes_list: List[bytes]) -> List[Tuple[str, str]]:
    """Extracts source code files directly or from uploaded .zip archives."""
    allowed_ext = (".c", ".h", ".cpp", ".hpp", ".cc", ".py", ".java", ".js", ".jsx", ".ts", ".tsx")
    extracted: List[Tuple[str, str]] = []
    for up, data in zip(files, raw_bytes_list):
        fname = up.filename or "source.c"
        if fname.lower().endswith(".zip"):
            try:
                with zipfile.ZipFile(io.BytesIO(data)) as zf:
                    for info in zf.infolist():
                        if not info.is_dir() and info.filename.lower().endswith(allowed_ext):
                            code_txt = zf.read(info.filename).decode("utf-8", errors="ignore")
                            extracted.append((os.path.basename(info.filename), code_txt))
            except Exception:
                pass
        else:
            extracted.append((os.path.basename(fname), data.decode("utf-8", errors="ignore")))
    return extracted


async def _read_validated_upload(up: UploadFile) -> bytes:
    data = await up.read()
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail=f"File {up.filename} exceeds max upload limit ({settings.max_upload_bytes} bytes).")
    return data


@app.get("/")
def read_root():
    return {
        "status": "online",
        "service": settings.app_name,
        "ai_engine": f"Amazon Bedrock ({bedrock_provider.model_id})",
        "version": settings.version,
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "bedrock_available": bedrock_provider.is_available(),
        "region": bedrock_provider.region_name,
        "s3_configured": bool(settings.s3_bucket_name),
        "storage_mode": "s3" if settings.s3_bucket_name else "local",
    }


@app.get("/api/sample-dataset")
def load_sample_dataset():
    """Loads, analyzes, and persists the Automotive Brake Control System (ABCS) sample dataset."""
    sample = load_sample_raw_artifacts()
    return run_full_analysis_pipeline(
        project_id="abcs-sample",
        project_name="Automotive Brake Control System (ABCS)",
        req_filename=sample["req_filename"],
        req_bytes=sample["req_bytes"],
        arch_filename=sample["arch_filename"],
        arch_bytes=sample["arch_bytes"],
        arxml_filename=sample["arxml_filename"],
        arxml_bytes=sample["arxml_bytes"],
        code_inputs=sample["code_files"],
        domain="Automotive / AUTOSAR ASIL-D",
        store_artifacts=True,
    )


# ---------------- Project Management APIs ----------------

@app.post("/api/projects")
def create_project(payload: ProjectCreate):
    project_id = f"proj-{uuid.uuid4().hex[:8]}"
    return db_manager.create_project(project_id, payload.name, payload.description or "", payload.domain or "Software Architecture")


@app.get("/api/projects")
def list_projects():
    return {"projects": db_manager.list_projects()}


@app.get("/api/projects/{project_id}")
def get_project(project_id: str):
    proj = db_manager.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    proj["artifacts"] = db_manager.list_artifacts(project_id)
    return proj


@app.delete("/api/projects/{project_id}")
def delete_project(project_id: str):
    if not db_manager.delete_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    return {"deleted": True, "project_id": project_id}


# ---------------- Per-Artifact Upload & Retrieval APIs ----------------

@app.post("/api/projects/{project_id}/requirements")
async def upload_project_requirements(project_id: str, file: UploadFile = File(...)):
    if not db_manager.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    data = await _read_validated_upload(file)
    uri = storage_service.store_artifact(project_id, "requirements", file.filename or "requirements.md", data)
    return db_manager.save_artifact(uuid.uuid4().hex[:12], project_id, "requirements", file.filename or "requirements.md", uri, data.decode("utf-8", errors="ignore"))


@app.get("/api/projects/{project_id}/requirements")
def get_project_requirements(project_id: str):
    proj = db_manager.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    latest = proj.get("latest_analysis") or {}
    return {"requirements": latest.get("requirements", [])}


@app.post("/api/projects/{project_id}/architecture")
async def upload_project_architecture(project_id: str, file: UploadFile = File(...)):
    if not db_manager.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    data = await _read_validated_upload(file)
    uri = storage_service.store_artifact(project_id, "architecture", file.filename or "architecture.json", data)
    return db_manager.save_artifact(uuid.uuid4().hex[:12], project_id, "architecture", file.filename or "architecture.json", uri, data.decode("utf-8", errors="ignore"))


@app.get("/api/projects/{project_id}/architecture")
def get_project_architecture(project_id: str):
    proj = db_manager.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    latest = proj.get("latest_analysis") or {}
    return {"architecture": latest.get("architecture")}


@app.post("/api/projects/{project_id}/arxml")
async def upload_project_arxml(project_id: str, file: UploadFile = File(...)):
    if not db_manager.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    data = await _read_validated_upload(file)
    uri = storage_service.store_artifact(project_id, "arxml", file.filename or "system.arxml", data)
    return db_manager.save_artifact(uuid.uuid4().hex[:12], project_id, "arxml", file.filename or "system.arxml", uri, data.decode("utf-8", errors="ignore"))


@app.get("/api/projects/{project_id}/arxml")
def get_project_arxml(project_id: str):
    proj = db_manager.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    latest = proj.get("latest_analysis") or {}
    return {"arxml_components": latest.get("arxml_components", [])}


@app.post("/api/projects/{project_id}/code")
async def upload_project_code(project_id: str, file: UploadFile = File(...)):
    if not db_manager.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    data = await _read_validated_upload(file)
    uri = storage_service.store_artifact(project_id, "source-code", file.filename or "source.c", data)
    return db_manager.save_artifact(uuid.uuid4().hex[:12], project_id, "code", file.filename or "source.c", uri, data.decode("utf-8", errors="ignore"))


@app.get("/api/projects/{project_id}/code")
def get_project_code(project_id: str):
    proj = db_manager.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    latest = proj.get("latest_analysis") or {}
    return {"code_files": latest.get("code_files", [])}


# ---------------- Analysis, Findings, Traceability & Report APIs ----------------

@app.post("/api/projects/{project_id}/analyze")
def analyze_stored_project(project_id: str):
    proj = db_manager.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")

    artifacts = db_manager.list_artifacts(project_id)
    req_art = next((a for a in artifacts if a["artifact_type"] == "requirements"), None)
    arch_art = next((a for a in artifacts if a["artifact_type"] == "architecture"), None)
    arxml_art = next((a for a in artifacts if a["artifact_type"] == "arxml"), None)
    code_arts = [a for a in artifacts if a["artifact_type"] == "code"]

    req_bytes = storage_service.load_artifact_bytes(req_art["storage_uri"]) if req_art else None
    arch_bytes = storage_service.load_artifact_bytes(arch_art["storage_uri"]) if arch_art else None
    arxml_bytes = storage_service.load_artifact_bytes(arxml_art["storage_uri"]) if arxml_art else None
    code_inputs: List[Tuple[str, str]] = []
    for ca in code_arts:
        raw = storage_service.load_artifact_bytes(ca["storage_uri"])
        text = raw.decode("utf-8", errors="ignore") if raw else (ca.get("content_text") or "")
        code_inputs.append((ca["filename"], text))

    return run_full_analysis_pipeline(
        project_id=project_id,
        project_name=proj["name"],
        req_filename=req_art["filename"] if req_art else None,
        req_bytes=req_bytes,
        arch_filename=arch_art["filename"] if arch_art else None,
        arch_bytes=arch_bytes,
        arxml_filename=arxml_art["filename"] if arxml_art else None,
        arxml_bytes=arxml_bytes,
        code_inputs=code_inputs,
        domain=proj.get("domain", "Software Architecture"),
        store_artifacts=False,
    )


@app.get("/api/projects/{project_id}/analysis/{analysis_id}")
def get_analysis_run_status(project_id: str, analysis_id: str):
    run = db_manager.get_analysis_run(analysis_id)
    if not run or run["project_id"] != project_id:
        raise HTTPException(status_code=404, detail="Analysis run not found")
    return run


@app.get("/api/projects/{project_id}/findings")
def get_project_findings(
    project_id: str,
    category: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
):
    proj = db_manager.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    findings = (proj.get("latest_analysis") or {}).get("findings", [])
    if category:
        findings = [f for f in findings if f.get("category", "").lower() == category.lower()]
    if severity:
        findings = [f for f in findings if f.get("severity", "").lower() == severity.lower()]
    return {"findings": findings}


@app.get("/api/projects/{project_id}/findings/{finding_id}")
def get_project_finding_detail(project_id: str, finding_id: str):
    proj = db_manager.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    findings = (proj.get("latest_analysis") or {}).get("findings", [])
    match = next((f for f in findings if f.get("id") == finding_id), None)
    if not match:
        raise HTTPException(status_code=404, detail="Finding not found")
    return match


@app.get("/api/projects/{project_id}/traceability")
def get_project_traceability(project_id: str):
    proj = db_manager.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"traceability_matrix": (proj.get("latest_analysis") or {}).get("traceability_matrix", [])}


@app.get("/api/projects/{project_id}/report")
def get_project_report(project_id: str, format: str = Query("json")):
    proj = db_manager.get_project(project_id)
    if not proj or not proj.get("latest_analysis"):
        raise HTTPException(status_code=404, detail="Analysis report not found")
    analysis = proj["latest_analysis"]

    if format.lower() == "markdown":
        lines = [
            f"# Architecture Review Report: {analysis['project_name']}",
            f"- **Health Score:** {analysis['health_score']}/100",
            f"- **Requirements Analyzed:** {len(analysis.get('requirements', []))}",
            f"- **Findings Identified:** {len(analysis.get('findings', []))}",
            "",
            "## Findings",
        ]
        for f in analysis.get("findings", []):
            lines.append(f"- **[{f['severity']}] {f['id']} — {f['title']}** (`{f['affected_component']}`): {f['recommendation']} | Evidence: `{f['evidence']}`")
        lines.append("\n## Traceability Matrix")
        for t in analysis.get("traceability_matrix", []):
            lines.append(f"- `{t['requirement_id']}` -> **{t['status']}** ({t.get('source_file') or 'N/A'}::{t.get('function_symbol') or 'N/A'})")
        return PlainTextResponse("\n".join(lines), media_type="text/markdown")

    return analysis


# ---------------- Direct Multi-Artifact Upload & Analyze ----------------

@app.post("/api/analyze")
async def run_analysis(
    project_name: Optional[str] = Form("Custom Architecture Project"),
    requirements_file: Optional[UploadFile] = File(None),
    architecture_file: Optional[UploadFile] = File(None),
    arxml_file: Optional[UploadFile] = File(None),
    code_file: Optional[UploadFile] = File(None),
    code_files: Optional[List[UploadFile]] = File(None),
):
    """
    Analyzes uploaded engineering artifacts (Requirements PDF/DOCX/MD/TXT,
    Architecture JSON/Draw.io/SVG/PNG, AUTOSAR ARXML, and C/C++/Python/Java/JS code or .zip).
    """
    if not any([requirements_file, architecture_file, arxml_file, code_file, code_files]):
        raise HTTPException(status_code=400, detail="Please upload at least one engineering artifact.")

    req_bytes = await _read_validated_upload(requirements_file) if requirements_file else None
    arch_bytes = await _read_validated_upload(architecture_file) if architecture_file else None
    arxml_bytes = await _read_validated_upload(arxml_file) if arxml_file else None

    uploaded_code_objs: List[UploadFile] = []
    if code_file:
        uploaded_code_objs.append(code_file)
    if code_files:
        uploaded_code_objs.extend(code_files)

    raw_code_bytes = [await _read_validated_upload(cf) for cf in uploaded_code_objs]
    code_inputs = _extract_code_uploads(uploaded_code_objs, raw_code_bytes)

    project_id = f"proj-{uuid.uuid4().hex[:8]}"
    return run_full_analysis_pipeline(
        project_id=project_id,
        project_name=project_name or "Custom Architecture Project",
        req_filename=requirements_file.filename if requirements_file else None,
        req_bytes=req_bytes,
        arch_filename=architecture_file.filename if architecture_file else None,
        arch_bytes=arch_bytes,
        arxml_filename=arxml_file.filename if arxml_file else None,
        arxml_bytes=arxml_bytes,
        code_inputs=code_inputs,
        store_artifacts=True,
    )


@app.get("/api/self-architecture")
def get_self_architecture_audit():
    """Returns live self-audit review of the platform's AWS Cloud & CDK Architecture."""
    return review_own_aws_architecture()


@app.post("/api/ai-chat")
def ai_chat_assistant(query: dict):
    """Invokes Amazon Bedrock RAG AI Assistant grounded in the active project's artifacts and findings."""
    user_prompt = query.get("prompt", "Summarize architecture and security risks.")
    project_id = query.get("project_id")

    project = db_manager.get_project(project_id) if project_id else None
    if not project:
        projects = db_manager.list_projects()
        if projects:
            project = db_manager.get_project(projects[0]["id"])

    if not project or not project.get("latest_analysis"):
        analysis = load_sample_dataset()
        active_pid = analysis["project_id"]
    else:
        analysis = project["latest_analysis"]
        active_pid = project["id"]

    retrieved_chunks = semantic_index.retrieve_relevant_chunks(active_pid, user_prompt, top_k=5)

    context = {
        "project_id": active_pid,
        "project_name": analysis.get("project_name"),
        "health_score": analysis.get("health_score"),
        "requirements": analysis.get("requirements", [])[:15],
        "findings": analysis.get("findings", [])[:15],
        "traceability_matrix": analysis.get("traceability_matrix", [])[:15],
        "architecture": analysis.get("architecture"),
        "retrieved_evidence": retrieved_chunks,
    }

    ai_response = bedrock_provider.generate_architecture_review(user_prompt, context)
    return {
        "prompt": user_prompt,
        "project_id": active_pid,
        "response": ai_response,
        "retrieved_evidence": retrieved_chunks,
        "provider": "Amazon Bedrock" if bedrock_provider.is_available() else "Bedrock RAG Engine (Local Evidence Mode)",
        "model": bedrock_provider.model_id,
    }
