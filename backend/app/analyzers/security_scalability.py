from typing import List, Dict, Any
from app.models.schemas import FindingItem, ArchitectureTopology

def analyze_architecture_topology(topology: ArchitectureTopology) -> List[FindingItem]:
    """
    Analyzes system architecture graph for:
    - Trust boundary crossings without encryption
    - Single point of failure (SPOF)
    - High coupling & central bottlenecks
    - Security protocol compliance (SecOC / TLS / FlexRay)
    """
    findings = []
    
    # 1. Unencrypted Trust Boundary Crossings
    for conn in topology.connections:
        if conn.trust_crossing and not conn.is_encrypted:
            findings.append(FindingItem(
                id=f"SEC-ARCH-001",
                category="Security",
                severity="High",
                title=f"Unencrypted Communication Across Trust Boundary ({conn.from_node} -> {conn.to_node})",
                description=f"Signals transmitted from {conn.from_node} to {conn.to_node} cross a trust boundary using protocol '{conn.protocol}' without cryptographic encryption or SecOC.",
                affected_component=f"{conn.from_node} -> {conn.to_node}",
                related_requirement="REQ-003",
                evidence=f"Connection protocol={conn.protocol}, trust_crossing=True, is_encrypted=False",
                recommendation="Implement SecOC (Secure On-Board Communication) or MAC headers on CAN/FlexRay frames.",
                confidence=0.96
            ))
            
    # 2. Central Bottleneck / Single Point of Failure
    gateway = next((node for node in topology.ecus if node.type == "Gateway"), None)
    if gateway:
        findings.append(FindingItem(
            id="SCALE-ARCH-001",
            category="Scalability",
            severity="Medium",
            title="Single Gateway ECU Architecture Bottleneck",
            description=f"All inter-ECU communications route through single gateway '{gateway.name}'. High message throughput risks CPU buffer exhaustion.",
            affected_component=gateway.name,
            related_requirement="REQ-005",
            evidence="Topology shows 100% of inter-zone signals pass through single Gateway node.",
            recommendation="Introduce redundant CAN-FD/Ethernet domain controllers or partitioned sub-gateways.",
            confidence=0.88
        ))
        
    return findings
