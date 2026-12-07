import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.analyzers.code_analyzer import analyze_source_code
from app.analyzers.security_scalability import analyze_architecture_topology
from app.models.schemas import ArchitectureTopology, ArchitectureNode, ArchitectureConnection, RequirementItem


class TestAnalyzers(unittest.TestCase):
    def test_code_analyzer_detects_custom_c_and_clean_python(self):
        c_code = """
const char* API_SECRET = "SUPER_SECRET_TOKEN_1234";
void compute_grid(int n) {
    float* buf = (float*)malloc(n * sizeof(float));
    for (int i = 0; i < n; i++) {
        for (int j = 0; j < n; j++) {
            buf[i] = (float)(i + j);
        }
    }
}
"""
        analysis = analyze_source_code("custom_module.c", c_code)
        cats = {f.category for f in analysis.findings}
        self.assertIn("CPU", cats)
        self.assertIn("RAM", cats)
        self.assertIn("Security", cats)
        self.assertIn("compute_grid", analysis.optimized_code_snippet)
        self.assertNotIn("BrakeController.c", str(analysis.findings))

        clean_py = """
def sum_values(nums):
    total = 0
    for n in nums:
        total += n
    return total
"""
        clean_res = analyze_source_code("clean.py", clean_py)
        self.assertEqual(clean_res.findings_count, 0)

    def test_architecture_analyzer_detects_spof_trust_and_latency(self):
        topo = ArchitectureTopology(
            system_name="Test Mesh",
            version="1.0",
            ecus=[
                ArchitectureNode(id="ext", name="External Sensor", type="Sensor", trust_zone="Untrusted External", criticality="Low"),
                ArchitectureNode(id="gw", name="Central Gateway", type="Gateway", trust_zone="DMZ", criticality="High"),
                ArchitectureNode(id="core", name="Safety Controller", type="Actuator", trust_zone="Trusted Safety Zone", criticality="ASIL-D"),
            ],
            connections=[
                ArchitectureConnection(from_node="ext", to_node="gw", protocol="CAN", is_encrypted=False, max_latency_ms=30, trust_crossing=True),
                ArchitectureConnection(from_node="gw", to_node="core", protocol="FlexRay", is_encrypted=False, max_latency_ms=35, trust_crossing=True),
            ],
        )
        reqs = [
            RequirementItem(
                id="REQ-1",
                title="Latency",
                category="Performance",
                priority="High",
                description="Respond within 50ms",
                constraints={"max_latency_ms": 50},
            )
        ]
        findings = analyze_architecture_topology(topo, requirements=reqs)
        titles = " ".join(f.title for f in findings)
        self.assertIn("Unencrypted Communication", titles)
        self.assertIn("Single Point of Failure", titles)
        self.assertIn("Latency Accumulation", titles)


if __name__ == "__main__":
    unittest.main()
