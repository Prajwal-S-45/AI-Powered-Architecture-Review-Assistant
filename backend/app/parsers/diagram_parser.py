import io
import json
import re
from typing import List, Dict, Any, Optional
from defusedxml import ElementTree as DET

from app.models.schemas import ArchitectureTopology, ArchitectureNode, ArchitectureConnection


def _guess_trust_zone(name: str) -> tuple[str, str, str]:
    lower = name.lower()
    if any(k in lower for k in ("gateway", "dmz", "proxy", "api gateway", "firewall")):
        return "Gateway", "DMZ / Trust Boundary", "High"
    if any(k in lower for k in ("sensor", "external", "infotainment", "telematics", "client", "user", "browser")):
        return "External / Edge", "Untrusted External", "Medium"
    if any(k in lower for k in ("brake", "safety", "ecu", "core", "database", "rds", "auth", "hsm", "bedrock")):
        return "Core / Safety", "Trusted Safety Zone", "High"
    return "Service", "Internal Zone", "Medium"


def _parse_json_topology(raw_text: str) -> Optional[ArchitectureTopology]:
    data = json.loads(raw_text)
    ecus_raw = data.get("ecus") or data.get("nodes") or data.get("components") or []
    conns_raw = data.get("connections") or data.get("edges") or []

    nodes: List[ArchitectureNode] = []
    for idx, n in enumerate(ecus_raw, start=1):
        name = str(n.get("name") or n.get("label") or n.get("id") or f"Component-{idx}")
        inferred_type, inferred_zone, inferred_crit = _guess_trust_zone(name)
        nodes.append(
            ArchitectureNode(
                id=str(n.get("id") or f"node_{idx}"),
                name=name,
                type=str(n.get("type") or inferred_type),
                trust_zone=str(n.get("trust_zone") or inferred_zone),
                criticality=str(n.get("criticality") or inferred_crit),
                hardware=n.get("hardware"),
            )
        )

    node_zones = {n.id: n.trust_zone for n in nodes}
    conns: List[ArchitectureConnection] = []
    for c in conns_raw:
        src = str(c.get("from") or c.get("from_node") or c.get("source") or "")
        dst = str(c.get("to") or c.get("to_node") or c.get("target") or "")
        if not src or not dst:
            continue
        trust_cross = c.get("trust_crossing")
        if trust_cross is None:
            trust_cross = node_zones.get(src, "") != node_zones.get(dst, "")
        conns.append(
            ArchitectureConnection(
                from_node=src,
                to_node=dst,
                protocol=str(c.get("protocol") or c.get("label") or "HTTP/CAN"),
                is_encrypted=bool(c.get("is_encrypted", False)),
                max_latency_ms=int(c.get("max_latency_ms", 10)),
                trust_crossing=bool(trust_cross),
            )
        )

    return ArchitectureTopology(
        system_name=str(data.get("system_name") or data.get("name") or "Uploaded Architecture"),
        version=str(data.get("version") or "1.0.0"),
        ecus=nodes,
        connections=conns,
    )


def _parse_drawio_topology(xml_text: str, filename: str) -> Optional[ArchitectureTopology]:
    root = DET.fromstring(xml_text)
    nodes_map: Dict[str, ArchitectureNode] = {}
    edges_raw: List[tuple[str, str, str]] = []

    for cell in root.iter("mxCell"):
        cid = cell.attrib.get("id", "")
        value = re.sub(r"<[^>]+>", " ", cell.attrib.get("value", "")).strip()
        is_vertex = cell.attrib.get("vertex") == "1"
        is_edge = cell.attrib.get("edge") == "1"

        if is_vertex and value:
            ntype, tzone, crit = _guess_trust_zone(value)
            nodes_map[cid] = ArchitectureNode(
                id=cid,
                name=value,
                type=ntype,
                trust_zone=tzone,
                criticality=crit,
            )
        elif is_edge:
            src = cell.attrib.get("source", "")
            dst = cell.attrib.get("target", "")
            if src and dst:
                edges_raw.append((src, dst, value))

    if not nodes_map:
        return None

    conns: List[ArchitectureConnection] = []
    for src, dst, label in edges_raw:
        if src in nodes_map and dst in nodes_map:
            proto = label or "CAN/Network"
            encrypted = any(k in proto.lower() for k in ("tls", "https", "secoc", "encrypted", "ssh"))
            conns.append(
                ArchitectureConnection(
                    from_node=src,
                    to_node=dst,
                    protocol=proto,
                    is_encrypted=encrypted,
                    max_latency_ms=10,
                    trust_crossing=nodes_map[src].trust_zone != nodes_map[dst].trust_zone,
                )
            )

    return ArchitectureTopology(
        system_name=f"Draw.io Architecture ({filename})",
        version="1.0.0",
        ecus=list(nodes_map.values()),
        connections=conns,
    )


def _parse_svg_topology(svg_text: str, filename: str) -> Optional[ArchitectureTopology]:
    root = DET.fromstring(svg_text)
    labels: List[str] = []
    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag in ("text", "tspan", "title") and elem.text:
            val = elem.text.strip()
            if val and val not in labels and len(val) <= 60:
                labels.append(val)

    if not labels:
        return None

    nodes: List[ArchitectureNode] = []
    for idx, label in enumerate(labels[:25], start=1):
        ntype, tzone, crit = _guess_trust_zone(label)
        nodes.append(
            ArchitectureNode(
                id=f"svg_node_{idx}",
                name=label,
                type=ntype,
                trust_zone=tzone,
                criticality=crit,
            )
        )

    # Infer sequential edges when SVG has no explicit edge metadata
    conns: List[ArchitectureConnection] = []
    for i in range(len(nodes) - 1):
        conns.append(
            ArchitectureConnection(
                from_node=nodes[i].id,
                to_node=nodes[i + 1].id,
                protocol="Inferred Path",
                is_encrypted=False,
                max_latency_ms=15,
                trust_crossing=nodes[i].trust_zone != nodes[i + 1].trust_zone,
            )
        )

    return ArchitectureTopology(
        system_name=f"SVG Architecture ({filename})",
        version="1.0.0",
        ecus=nodes,
        connections=conns,
    )


def _parse_text_arrow_topology(text: str, filename: str) -> Optional[ArchitectureTopology]:
    """Parses arrow-based architecture descriptions such as 'Sensor -> Gateway -> Brake ECU'."""
    edges_raw: List[tuple[str, str]] = []
    nodes_by_name: Dict[str, ArchitectureNode] = {}

    for line in text.splitlines():
        if "->" in line or "→" in line:
            parts = [p.strip() for p in re.split(r"->|→", line) if p.strip()]
            for p in parts:
                if p not in nodes_by_name:
                    ntype, tzone, crit = _guess_trust_zone(p)
                    nodes_by_name[p] = ArchitectureNode(
                        id=re.sub(r"[^a-zA-Z0-9_]", "_", p.lower()),
                        name=p,
                        type=ntype,
                        trust_zone=tzone,
                        criticality=crit,
                    )
            for i in range(len(parts) - 1):
                edges_raw.append((parts[i], parts[i + 1]))

    if not nodes_by_name:
        return None

    conns = [
        ArchitectureConnection(
            from_node=nodes_by_name[s].id,
            to_node=nodes_by_name[d].id,
            protocol="Unspecified Link",
            is_encrypted=False,
            max_latency_ms=10,
            trust_crossing=nodes_by_name[s].trust_zone != nodes_by_name[d].trust_zone,
        )
        for s, d in edges_raw
    ]
    return ArchitectureTopology(
        system_name=f"Text Topology ({filename})",
        version="1.0.0",
        ecus=list(nodes_by_name.values()),
        connections=conns,
    )


def parse_architecture_diagram(filename: str, raw_bytes: bytes) -> ArchitectureTopology:
    """
    Parses JSON, Draw.io (.drawio/.xml), SVG, text arrow graphs, or raster image
    architecture diagrams into a unified ArchitectureTopology graph.
    """
    lower = (filename or "").lower()

    if lower.endswith((".png", ".jpg", ".jpeg")):
        width, height, fmt = 0, 0, "IMAGE"
        try:
            from PIL import Image
            with Image.open(io.BytesIO(raw_bytes)) as img:
                width, height = img.size
                fmt = img.format or "IMAGE"
        except Exception:
            pass

        return ArchitectureTopology(
            system_name=f"Diagram Image ({filename})",
            version="1.0.0",
            ecus=[
                ArchitectureNode(
                    id="img_diagram_root",
                    name=f"{filename} ({fmt} {width}x{height})",
                    type="Diagram Image",
                    trust_zone="Unverified Visual Diagram",
                    criticality="Medium",
                    hardware="Requires Bedrock Vision / Draw.io / JSON export for component-level graph",
                )
            ],
            connections=[],
        )

    text = raw_bytes.decode("utf-8", errors="ignore").strip()
    if not text:
        return ArchitectureTopology(system_name="Empty Architecture", version="1.0.0", ecus=[], connections=[])

    if lower.endswith(".json") or text.startswith("{"):
        try:
            topo = _parse_json_topology(text)
            if topo:
                return topo
        except Exception:
            pass

    if "<mxfile" in text or "<mxGraphModel" in text or lower.endswith(".drawio"):
        try:
            topo = _parse_drawio_topology(text, filename)
            if topo:
                return topo
        except Exception:
            pass

    if "<svg" in text or lower.endswith(".svg"):
        try:
            topo = _parse_svg_topology(text, filename)
            if topo:
                return topo
        except Exception:
            pass

    topo = _parse_text_arrow_topology(text, filename)
    if topo:
        return topo

    return ArchitectureTopology(system_name=filename or "Uploaded Architecture", version="1.0.0", ecus=[], connections=[])
