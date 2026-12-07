import os
import sys
import unittest
import uuid

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.responses import PlainTextResponse

from app.main import (
    health_check,
    load_sample_dataset,
    ai_chat_assistant,
    get_project_report,
    delete_project,
    get_self_architecture_audit,
    create_project,
    list_projects,
    get_project_findings,
    get_project_traceability,
)
from app.models.schemas import ProjectCreate
from app.services.project_service import run_full_analysis_pipeline


class TestApiAndTraceability(unittest.TestCase):
    def test_health_and_sample_dataset(self):
        health = health_check()
        self.assertEqual(health["status"], "healthy")

        data = load_sample_dataset()
        self.assertEqual(data["project_id"], "abcs-sample")
        self.assertGreaterEqual(len(data["requirements"]), 7)
        self.assertGreaterEqual(len(data["findings"]), 5)
        self.assertEqual(len(data["traceability_matrix"]), len(data["requirements"]))

    def test_custom_upload_and_ai_chat_isolation(self):
        req_md = b"### REQ-901: Battery Voltage Monitor\n- **Category**: Performance\n- **Description**: monitor_battery_cells shall run in O(N) without dynamic allocation.\n"
        code_py = """
def monitor_battery_cells(cells):
    for c in cells:
        for d in cells:
            pass
    return len(cells)
"""
        pid = f"proj-{uuid.uuid4().hex[:8]}"
        payload = run_full_analysis_pipeline(
            project_id=pid,
            project_name="EV Battery Suite",
            req_filename="battery_reqs.md",
            req_bytes=req_md,
            code_inputs=[("battery_monitor.py", code_py)],
            store_artifacts=True,
        )
        self.assertEqual(payload["project_name"], "EV Battery Suite")
        self.assertEqual(payload["code_files"][0]["filename"], "battery_monitor.py")
        self.assertEqual(payload["traceability_matrix"][0]["requirement_id"], "REQ-901")
        self.assertEqual(payload["traceability_matrix"][0]["source_file"], "battery_monitor.py")
        self.assertEqual(payload["traceability_matrix"][0]["status"], "PARTIALLY_IMPLEMENTED")

        # Verify findings, traceability & markdown report endpoints
        findings_resp = get_project_findings(pid, category=None, severity=None)
        self.assertGreaterEqual(len(findings_resp["findings"]), 1)
        trace_resp = get_project_traceability(pid)
        self.assertEqual(len(trace_resp["traceability_matrix"]), 1)

        # Verify AI Chat uses the custom project's RAG context, not ABCS sample
        chat_data = ai_chat_assistant({"prompt": "Analyze CPU bottleneck", "project_id": pid})
        self.assertEqual(chat_data["project_id"], pid)
        self.assertIn("EV Battery Suite", chat_data["response"])
        self.assertIn("battery_monitor.py", chat_data["response"])

        rep = get_project_report(pid, format="markdown")
        self.assertIsInstance(rep, PlainTextResponse)
        assert isinstance(rep, PlainTextResponse)
        self.assertIn("EV Battery Suite", bytes(rep.body).decode("utf-8"))

        dele = delete_project(pid)
        self.assertTrue(dele["deleted"])

    def test_project_crud_and_self_architecture_audit(self):
        created = create_project(ProjectCreate(name="Temp CRUD Project", domain="Cloud"))
        pid = created["id"]
        listed = list_projects()["projects"]
        self.assertTrue(any(p["id"] == pid for p in listed))
        delete_project(pid)

        audit = get_self_architecture_audit()
        self.assertGreater(audit.overall_health_score, 70)
        self.assertGreaterEqual(len(audit.aws_services_analyzed), 5)


if __name__ == "__main__":
    unittest.main()
