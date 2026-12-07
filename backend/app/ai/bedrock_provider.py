import json
from typing import Dict, Any, List

from app.config import settings
from app.ai.provider import AIProvider


class BedrockAIProvider(AIProvider):
    """
    Amazon Bedrock AI Reasoning Provider.
    Invokes Amazon Bedrock Foundation Models (Claude 3) and optional Bedrock Knowledge Bases
    for RAG-grounded architecture reviews. Falls back to dynamic context-grounded reasoning
    when AWS credentials or network access are unavailable.
    """

    def __init__(self, region_name: str | None = None, model_id: str | None = None):
        self.region_name = region_name or settings.aws_region
        self.model_id = model_id or settings.bedrock_model_id
        self.knowledge_base_id = settings.bedrock_kb_id
        self.bedrock_client = None
        self.bedrock_agent_client = None

        try:
            import boto3
            from botocore.config import Config
            session = boto3.Session(region_name=self.region_name)
            if session.get_credentials() is not None:
                cfg = Config(connect_timeout=2, read_timeout=10, retries={"max_attempts": 1})
                self.bedrock_client = session.client("bedrock-runtime", config=cfg)
                if self.knowledge_base_id:
                    self.bedrock_agent_client = session.client("bedrock-agent-runtime", config=cfg)
        except Exception:
            self.bedrock_client = None
            self.bedrock_agent_client = None

    def is_available(self) -> bool:
        return self.bedrock_client is not None

    def generate_architecture_review(self, prompt: str, context: Dict[str, Any]) -> str:
        # 1. Optional Bedrock Knowledge Base RAG path
        if self.bedrock_agent_client and self.knowledge_base_id:
            try:
                resp = self.bedrock_agent_client.retrieve_and_generate(
                    input={"text": f"{prompt}\n\nProject Context:\n{json.dumps(context, default=str)[:4000]}"},
                    retrieveAndGenerateConfiguration={
                        "type": "KNOWLEDGE_BASE",
                        "knowledgeBaseConfiguration": {
                            "knowledgeBaseId": self.knowledge_base_id,
                            "modelArn": f"arn:aws:bedrock:{self.region_name}::foundation-model/{self.model_id}",
                        },
                    },
                )
                text = resp.get("output", {}).get("text")
                if text:
                    return text
            except Exception:
                pass

        # 2. Direct Bedrock Runtime model invocation with retrieved RAG context
        if self.bedrock_client:
            try:
                payload = {
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 1500,
                    "messages": [
                        {
                            "role": "user",
                            "content": (
                                "You are an expert Software & Automotive Architecture Review Assistant.\n"
                                "Use ONLY the provided project evidence and retrieved context. Never fabricate file names or line numbers.\n"
                                f"Project Context & Retrieved Evidence:\n{json.dumps(context, indent=2, default=str)}\n\n"
                                f"User Question: {prompt}"
                            ),
                        }
                    ],
                }
                response = self.bedrock_client.invoke_model(
                    modelId=self.model_id,
                    body=json.dumps(payload),
                )
                response_body = json.loads(response.get("body").read())
                return response_body["content"][0]["text"]
            except Exception:
                return self._fallback_reasoning(prompt, context)

        return self._fallback_reasoning(prompt, context)

    def _fallback_reasoning(self, prompt: str, context: Dict[str, Any]) -> str:
        """
        Dynamic context-grounded reasoning fallback using the active project's
        parsed requirements, findings, traceability links, and retrieved RAG chunks.
        """
        project_name = context.get("project_name", "Active Project")
        health_score = context.get("health_score", "N/A")
        findings: List[Dict[str, Any]] = context.get("findings", [])
        traceability: List[Dict[str, Any]] = context.get("traceability_matrix", [])
        retrieved: List[Dict[str, Any]] = context.get("retrieved_evidence", [])

        q_lower = (prompt or "").lower()
        matching_findings = [
            f for f in findings
            if any(tok in json.dumps(f).lower() for tok in q_lower.split() if len(tok) > 2)
        ] or findings[:5]

        lines = [
            f"### Amazon Bedrock Evidence-Grounded Review — {project_name}",
            f"**Health Score:** {health_score}/100 | **Mode:** Deterministic Evidence Engine (AWS Bedrock Fallback)",
            "",
        ]

        if retrieved:
            lines.append("**Top Retrieved Project Evidence (RAG):**")
            for chunk in retrieved[:3]:
                lines.append(f"- `{chunk['artifact_type']}` ({chunk['source_ref']}, relevance={chunk['score']}): {chunk['text'][:160]}...")
            lines.append("")

        if matching_findings:
            lines.append("**Relevant Findings:**")
            for idx, f in enumerate(matching_findings[:5], start=1):
                req_ref = f" | Requirement: `{f['related_requirement']}`" if f.get("related_requirement") else ""
                line_ref = f" (line {f['line_number']})" if f.get("line_number") else ""
                lines.extend([
                    f"{idx}. **[{f['severity']}] {f['title']}** (`{f['category']}`{req_ref})",
                    f"   - **Component:** `{f['affected_component']}`{line_ref}",
                    f"   - **Evidence:** `{f['evidence']}`",
                    f"   - **Recommendation:** {f['recommendation']}",
                ])
            lines.append("")
        else:
            lines.append("No static or architectural findings matched this query in the active project.\n")

        if traceability:
            not_impl = [t for t in traceability if t.get("status") in ("NOT_IMPLEMENTED", "PARTIALLY_IMPLEMENTED")]
            if not_impl:
                lines.append("**Requirement Traceability Gaps:**")
                for t in not_impl[:4]:
                    lines.append(f"- `{t['requirement_id']}` -> **{t['status']}**: {t.get('gap_reason') or 'Requires verification'}")

        return "\n".join(lines)
