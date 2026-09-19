import os
import json
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional

from app.models.schemas import (
    RequirementItem, ArchitectureTopology, ARXMLComponent,
    FindingItem, TraceabilityLink, AnalysisReport, SelfArchitectureReview
)
from app.parsers.requirement_parser import parse_requirements_text
from app.parsers.arxml_parser import parse_arxml_content
from app.analyzers.code_analyzer import analyze_source_code
from app.analyzers.security_scalability import analyze_architecture_topology
from app.traceability.traceability_engine import build_traceability_matrix
from app.ai.bedrock_provider import BedrockAIProvider
from app.ai.self_architecture_reviewer import review_own_aws_architecture

app = FastAPI(
    title="AI-Powered Architecture Review Assistant API",
    description="Backend API for cross-artifact analysis, AUTOSAR ARXML parsing, CPU/RAM optimization, and Amazon Bedrock AI reasoning.",
    version="1.0.0"
)

# Enable CORS for React Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

bedrock_provider = BedrockAIProvider()

# Helper to load sample files
SAMPLE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "sample-data"))

def get_sample_files():
    req_path = os.path.join(SAMPLE_DIR, "requirements.md")
    arxml_path = os.path.join(SAMPLE_DIR, "brake_system.arxml")
    c_code_path = os.path.join(SAMPLE_DIR, "BrakeController.c")
    py_code_path = os.path.join(SAMPLE_DIR, "SecurityGateway.py")
    arch_path = os.path.join(SAMPLE_DIR, "architecture.json")
    
    req_txt = open(req_path, "r", encoding="utf-8").read() if os.path.exists(req_path) else ""
    arxml_txt = open(arxml_path, "r", encoding="utf-8").read() if os.path.exists(arxml_path) else ""
    c_code = open(c_code_path, "r", encoding="utf-8").read() if os.path.exists(c_code_path) else ""
    py_code = open(py_code_path, "r", encoding="utf-8").read() if os.path.exists(py_code_path) else ""
    arch_json = json.load(open(arch_path, "r", encoding="utf-8")) if os.path.exists(arch_path) else {}
    
    return req_txt, arxml_txt, c_code, py_code, arch_json

@app.get("/")
def read_root():
    return {
        "status": "online",
        "service": "AI-Powered Architecture Review Assistant API",
        "ai_engine": "Amazon Bedrock (Claude 3 / Titan)",
        "version": "1.0.0"
    }

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "bedrock_available": bedrock_provider.bedrock_client is not None,
        "region": bedrock_provider.region_name
    }

@app.get("/api/sample-dataset")
def load_sample_dataset():
    """Returns pre-loaded Automotive Brake Control System sample data."""
    req_txt, arxml_txt, c_code, py_code, arch_json = get_sample_files()
    
    requirements = parse_requirements_text(req_txt)
    arxml_components = parse_arxml_content(arxml_txt)
    c_analysis = analyze_source_code("BrakeController.c", c_code)
    py_analysis = analyze_source_code("SecurityGateway.py", py_code)
    
    topology = ArchitectureTopology(**arch_json) if arch_json else ArchitectureTopology(
        system_name="Brake ECU System", version="1.0", ecus=[], connections=[]
    )
    arch_findings = analyze_architecture_topology(topology)
    
    all_findings = []
    all_findings.extend(c_analysis.findings)
    all_findings.extend(py_analysis.findings)
    all_findings.extend(arch_findings)
    
    matrix = build_traceability_matrix(requirements, arxml_components, [c_analysis, py_analysis])
    
    # Calculate System Health Score
    critical_count = sum(1 for f in all_findings if f.severity == "Critical")
    high_count = sum(1 for f in all_findings if f.severity == "High")
    health_score = max(10, 100 - (critical_count * 20 + high_count * 10))
    
    return {
        "project_name": "Automotive Brake Control System (ABCS)",
        "health_score": health_score,
        "requirements": requirements,
        "architecture": topology,
        "arxml_components": arxml_components,
        "code_files": [
            {
                "filename": "BrakeController.c",
                "content": c_code,
                "analysis": c_analysis
            },
            {
                "filename": "SecurityGateway.py",
                "content": py_code,
                "analysis": py_analysis
            }
        ],
        "findings": all_findings,
        "traceability_matrix": matrix,
        "raw_files": {
            "requirements_md": req_txt,
            "brake_system_arxml": arxml_txt
        }
    }

@app.post("/api/analyze")
async def run_analysis(
    requirements_file: Optional[UploadFile] = File(None),
    arxml_file: Optional[UploadFile] = File(None),
    code_file: Optional[UploadFile] = File(None)
):
    """
    Analyzes uploaded engineering artifacts (Requirements, ARXML, Code).
    """
    req_txt, arxml_txt, c_code, py_code, arch_json = get_sample_files()
    
    if requirements_file:
        content = await requirements_file.read()
        req_txt = content.decode("utf-8", errors="ignore")
        
    if arxml_file:
        content = await arxml_file.read()
        arxml_txt = content.decode("utf-8", errors="ignore")
        
    if code_file:
        content = await code_file.read()
        c_code = content.decode("utf-8", errors="ignore")
        
    requirements = parse_requirements_text(req_txt)
    arxml_components = parse_arxml_content(arxml_txt)
    c_analysis = analyze_source_code("UploadedSource.c", c_code)
    
    topology = ArchitectureTopology(**arch_json) if arch_json else ArchitectureTopology(
        system_name="Uploaded Architecture", version="1.0", ecus=[], connections=[]
    )
    arch_findings = analyze_architecture_topology(topology)
    
    all_findings = c_analysis.findings + arch_findings
    matrix = build_traceability_matrix(requirements, arxml_components, [c_analysis])
    
    critical_count = sum(1 for f in all_findings if f.severity == "Critical")
    high_count = sum(1 for f in all_findings if f.severity == "High")
    health_score = max(10, 100 - (critical_count * 20 + high_count * 10))
    
    return {
        "project_name": "Uploaded Custom Project",
        "health_score": health_score,
        "requirements": requirements,
        "architecture": topology,
        "arxml_components": arxml_components,
        "code_files": [{"filename": "UploadedSource.c", "content": c_code, "analysis": c_analysis}],
        "findings": all_findings,
        "traceability_matrix": matrix
    }

@app.get("/api/self-architecture")
def get_self_architecture_audit():
    """Returns self-audit review of the platform's AWS Cloud Architecture."""
    return review_own_aws_architecture()

@app.post("/api/ai-chat")
def ai_chat_assistant(query: dict):
    """Invokes Amazon Bedrock RAG AI Assistant for project context reasoning."""
    user_prompt = query.get("prompt", "Analyze system security risk")
    sample_req, sample_arxml, c_code, py_code, arch_json = get_sample_files()
    
    context = {
        "requirements": sample_req[:400],
        "findings_summary": "Detected O(N^2) loop in BrakeController.c, hardcoded secret key, and missing SecOC in SecurityGateway.py",
        "architecture": arch_json
    }
    
    ai_response = bedrock_provider.generate_architecture_review(user_prompt, context)
    return {
        "prompt": user_prompt,
        "response": ai_response,
        "provider": "Amazon Bedrock",
        "model": bedrock_provider.model_id
    }
