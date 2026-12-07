from pydantic import BaseModel, Field, ConfigDict
from typing import List, Dict, Any, Optional


class RequirementItem(BaseModel):
    id: str
    title: str
    category: str
    priority: str
    description: str
    constraints: Dict[str, Any] = {}
    source_file: Optional[str] = None


class ArchitectureNode(BaseModel):
    id: str
    name: str
    type: str
    trust_zone: str
    criticality: str
    hardware: Optional[str] = None


class ArchitectureConnection(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_node: str = Field(alias="from")
    to_node: str = Field(alias="to")
    protocol: str
    is_encrypted: bool
    max_latency_ms: int
    trust_crossing: bool


class ArchitectureTopology(BaseModel):
    system_name: str
    version: str
    ecus: List[ArchitectureNode]
    connections: List[ArchitectureConnection]


class RunnableEntity(BaseModel):
    name: str
    can_be_concurrent: bool
    min_interval: float
    symbol: str


class ARXMLComponent(BaseModel):
    short_name: str
    component_type: str
    ports: List[Dict[str, Any]] = []
    runnables: List[RunnableEntity] = []
    events: List[Dict[str, Any]] = []
    interfaces: List[Dict[str, Any]] = []


class FindingItem(BaseModel):
    id: str
    category: str  # Security, Scalability, Performance, CPU, RAM, CodeQuality, Traceability
    severity: str  # Critical, High, Medium, Low, Info
    title: str
    description: str
    affected_component: str
    related_requirement: Optional[str] = None
    evidence: str
    recommendation: str
    confidence: float
    line_number: Optional[int] = None
    code_snippet: Optional[str] = None


class TraceabilityLink(BaseModel):
    requirement_id: str
    req_description: str
    architecture_component: Optional[str] = None
    arxml_entity: Optional[str] = None
    source_file: Optional[str] = None
    function_symbol: Optional[str] = None
    status: str  # IMPLEMENTED, PARTIALLY_IMPLEMENTED, NOT_IMPLEMENTED, UNCERTAIN
    gap_reason: Optional[str] = None
    confidence: float
    evidence: Optional[str] = None


class CodeFileAnalysis(BaseModel):
    filename: str
    language: str
    lines_of_code: int
    complexity_score: str
    findings_count: int
    findings: List[FindingItem] = []
    optimized_code_snippet: Optional[str] = None
    functions: List[Dict[str, Any]] = []


class AWSComponentReview(BaseModel):
    component: str
    role: str
    security_eval: str
    scalability_eval: str
    performance_eval: str


class SelfArchitectureReview(BaseModel):
    title: str
    overall_health_score: int
    aws_services_analyzed: List[AWSComponentReview]
    key_strengths: List[str]
    identified_risks: List[str]
    optimization_roadmap: List[str]


class AnalysisReport(BaseModel):
    project_id: Optional[str] = None
    project_name: str
    created_at: str
    health_score: int
    requirements_count: int
    arxml_components_count: int
    code_files_count: int
    findings: List[FindingItem]
    traceability_matrix: List[TraceabilityLink]
    self_architecture_review: Optional[SelfArchitectureReview] = None


class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = ""
    domain: Optional[str] = "Automotive / Software Architecture"


class ProjectSummary(BaseModel):
    id: str
    name: str
    description: str = ""
    domain: str = "Automotive / Software Architecture"
    created_at: str
    updated_at: str
    health_score: Optional[int] = None
    requirements_count: int = 0
    findings_count: int = 0
    status: str = "CREATED"


class AnalysisRunStatus(BaseModel):
    analysis_id: str
    project_id: str
    status: str  # PENDING, RUNNING, COMPLETED, FAILED
    started_at: str
    completed_at: Optional[str] = None
    stage: str = "QUEUED"
    summary: Dict[str, Any] = {}
