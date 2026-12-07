from typing import List, Optional
import networkx as nx
from app.models.schemas import FindingItem, ArchitectureTopology, RequirementItem


def _find_req_id(requirements: Optional[List[RequirementItem]], keywords: List[str]) -> Optional[str]:
    if not requirements:
        return None
    for req in requirements:
        text = f"{req.title} {req.description} {req.category}".lower()
        if any(k in text for k in keywords):
            return req.id
    return None


def analyze_architecture_topology(
    topology: ArchitectureTopology,
    requirements: Optional[List[RequirementItem]] = None,
) -> List[FindingItem]:
    """
    Performs graph-based architecture review using NetworkX:
    - Unencrypted trust boundary crossings
    - Direct untrusted-to-critical exposure bypassing DMZ/Gateway
    - Single points of failure (articulation points) and high-degree bottlenecks
    - Multi-hop latency budget risks vs requirement latency constraints
    - Cyclic dependencies
    """
    findings: List[FindingItem] = []
    if not topology.ecus and not topology.connections:
        return findings

    node_map = {n.id: n for n in topology.ecus}
    graph = nx.DiGraph()
    for n in topology.ecus:
        graph.add_node(n.id, **n.model_dump())
    for c in topology.connections:
        graph.add_edge(c.from_node, c.to_node, **c.model_dump())

    sec_req = _find_req_id(requirements, ["secoc", "encrypt", "auth", "trust"])
    scale_req = _find_req_id(requirements, ["scale", "queue", "async", "gateway", "bottleneck"])
    perf_req = _find_req_id(requirements, ["latency", "ms", "respond", "real-time"])

    # 1. Unencrypted Trust Boundary Crossings
    sec_idx = 1
    for conn in topology.connections:
        src_name = node_map[conn.from_node].name if conn.from_node in node_map else conn.from_node
        dst_name = node_map[conn.to_node].name if conn.to_node in node_map else conn.to_node
        if conn.trust_crossing and not conn.is_encrypted:
            findings.append(
                FindingItem(
                    id=f"SEC-ARCH-{sec_idx:03d}",
                    category="Security",
                    severity="High",
                    title=f"Unencrypted Communication Across Trust Boundary ({src_name} -> {dst_name})",
                    description=(
                        f"Signals transmitted from {src_name} to {dst_name} cross a trust boundary "
                        f"using '{conn.protocol}' without encryption or message authentication."
                    ),
                    affected_component=f"{src_name} -> {dst_name}",
                    related_requirement=sec_req,
                    evidence=f"protocol={conn.protocol}, trust_crossing=True, is_encrypted=False",
                    recommendation="Enable SecOC MAC headers (automotive) or mTLS/TLS encryption across trust boundaries.",
                    confidence=0.96,
                )
            )
            sec_idx += 1

        # Direct untrusted -> ASIL-D/Critical exposure
        src_node = node_map.get(conn.from_node)
        dst_node = node_map.get(conn.to_node)
        if src_node and dst_node:
            if "untrusted" in src_node.trust_zone.lower() and dst_node.criticality.upper() in ("ASIL-D", "CRITICAL", "HIGH") and "trusted" in dst_node.trust_zone.lower():
                findings.append(
                    FindingItem(
                        id=f"SEC-ARCH-{sec_idx:03d}",
                        category="Security",
                        severity="Critical",
                        title=f"Direct Untrusted Connection to Critical Node ({dst_node.name})",
                        description=f"Untrusted node '{src_node.name}' connects directly to trusted critical node '{dst_node.name}' without DMZ/Gateway mediation.",
                        affected_component=f"{src_node.name} -> {dst_node.name}",
                        related_requirement=sec_req,
                        evidence=f"Source zone={src_node.trust_zone}, Target zone={dst_node.trust_zone} ({dst_node.criticality})",
                        recommendation="Insert an authenticated Security Gateway / DMZ boundary with strict packet filtering.",
                        confidence=0.94,
                    )
                )
                sec_idx += 1

    # 2. Central Bottlenecks & Articulation Points (SPOF)
    undirected = graph.to_undirected()
    spof_nodes = set(nx.articulation_points(undirected)) if len(undirected.nodes) >= 3 else set()
    high_degree_nodes = {n for n, deg in undirected.degree() if deg >= 2 and (node_map.get(n) and "gateway" in node_map[n].type.lower())}
    bottlenecks = spof_nodes | high_degree_nodes

    for idx, node_id in enumerate(sorted(bottlenecks), start=1):
        node = node_map.get(node_id)
        name = node.name if node else node_id
        deg = undirected.degree(node_id)
        findings.append(
            FindingItem(
                id=f"SCALE-ARCH-{idx:03d}",
                category="Scalability",
                severity="Medium",
                title=f"Central Bottleneck / Single Point of Failure: {name}",
                description=(
                    f"Node '{name}' has {deg} connected links and acts as a critical bridge in the topology. "
                    "High traffic or node failure degrades or partitions dependent components."
                ),
                affected_component=name,
                related_requirement=scale_req,
                evidence=f"Graph degree={deg}; articulation_point={node_id in spof_nodes}",
                recommendation="Introduce redundant paths, domain partitioning, or asynchronous message queuing.",
                confidence=0.89,
            )
        )

    # 3. Multi-hop Critical Path Latency Analysis
    if len(graph.edges) >= 2:
        # Compute max cumulative latency across simple paths of length >= 2
        best_latency = 0
        best_path: List[str] = []
        nodes_list = list(graph.nodes)
        for src in nodes_list:
            for dst in nodes_list:
                if src == dst:
                    continue
                for path in nx.all_simple_paths(graph, src, dst, cutoff=6):
                    if len(path) >= 3:
                        total_lat = sum(graph[path[i]][path[i + 1]].get("max_latency_ms", 0) for i in range(len(path) - 1))
                        if total_lat > best_latency:
                            best_latency = total_lat
                            best_path = path

        latency_budget = None
        if requirements:
            latencies = [r.constraints["max_latency_ms"] for r in requirements if "max_latency_ms" in (r.constraints or {})]
            if latencies:
                latency_budget = min(latencies)

        if best_path and (latency_budget is None or best_latency >= latency_budget * 0.3):
            path_names = " -> ".join(node_map[p].name if p in node_map else p for p in best_path)
            severity = "High" if (latency_budget and best_latency > latency_budget) else "Medium"
            findings.append(
                FindingItem(
                    id="PERF-ARCH-001",
                    category="Performance",
                    severity=severity,
                    title="Multi-Stage Communication Path Latency Accumulation",
                    description=(
                        f"End-to-end path ({path_names}) spans {len(best_path) - 1} hops with {best_latency}ms cumulative link budget"
                        + (f" against a {latency_budget}ms requirement." if latency_budget else ".")
                    ),
                    affected_component=path_names,
                    related_requirement=perf_req,
                    evidence=f"Hops={len(best_path) - 1}, Summed Link Latency={best_latency}ms",
                    recommendation="Enforce per-stage latency budgets, reduce synchronous hops, or upgrade critical links.",
                    confidence=0.88,
                )
            )

    # 4. Cyclic Dependency Check
    cycles = list(nx.simple_cycles(graph))
    if cycles:
        cycle_str = " -> ".join(node_map[n].name if n in node_map else n for n in cycles[0] + [cycles[0][0]])
        findings.append(
            FindingItem(
                id="SCALE-ARCH-CYCLE",
                category="Scalability",
                severity="Medium",
                title="Cyclic Dependency Detected in Architecture Graph",
                description=f"Circular communication loop ({cycle_str}) creates tight coupling and deadlock risk.",
                affected_component=cycle_str,
                related_requirement=scale_req,
                evidence=f"Detected {len(cycles)} cycle(s): {cycle_str}",
                recommendation="Break cycle using event-driven pub/sub or unidirectional data flow.",
                confidence=0.92,
            )
        )

    return findings
