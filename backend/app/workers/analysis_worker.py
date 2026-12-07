"""
Async ECS / SQS Analysis Worker entrypoint for heavy artifact parsing & review jobs.
"""
import json
import os
import sys
from app.database import db_manager
from app.services.s3_service import storage_service
from app.services.project_service import run_full_analysis_pipeline


def process_job_payload(payload: dict) -> dict:
    project_id = payload["project_id"]
    proj = db_manager.get_project(project_id)
    if not proj:
        raise ValueError(f"Project {project_id} not found")

    artifacts = db_manager.list_artifacts(project_id)
    req_art = next((a for a in artifacts if a["artifact_type"] == "requirements"), None)
    arch_art = next((a for a in artifacts if a["artifact_type"] == "architecture"), None)
    arxml_art = next((a for a in artifacts if a["artifact_type"] == "arxml"), None)
    code_arts = [a for a in artifacts if a["artifact_type"] == "code"]

    req_bytes = storage_service.load_artifact_bytes(req_art["storage_uri"]) if req_art else None
    arch_bytes = storage_service.load_artifact_bytes(arch_art["storage_uri"]) if arch_art else None
    arxml_bytes = storage_service.load_artifact_bytes(arxml_art["storage_uri"]) if arxml_art else None
    code_inputs = []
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


if __name__ == "__main__":
    job_env = os.getenv("ANALYSIS_JOB_JSON")
    if job_env:
        result = process_job_payload(json.loads(job_env))
        print(json.dumps({"status": "COMPLETED", "project_id": result["project_id"], "health_score": result["health_score"]}))
    elif len(sys.argv) > 1:
        result = process_job_payload({"project_id": sys.argv[1]})
        print(json.dumps({"status": "COMPLETED", "project_id": result["project_id"], "health_score": result["health_score"]}))
    else:
        print("Analysis worker ready. Pass project_id or set ANALYSIS_JOB_JSON.")
