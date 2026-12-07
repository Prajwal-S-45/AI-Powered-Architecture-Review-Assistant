import io
import json
import re
import zipfile
import zlib
import xml.etree.ElementTree as ET
from typing import List, Dict, Any, Optional

from app.models.schemas import RequirementItem


def extract_text_from_docx(data: bytes) -> str:
    """Extracts readable text from a .docx archive using stdlib zipfile + XML."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            if "word/document.xml" not in zf.namelist():
                return ""
            xml_bytes = zf.read("word/document.xml")
        root = ET.fromstring(xml_bytes)
        paragraphs: List[str] = []
        for p in root.iter():
            if p.tag.endswith("}p") or p.tag == "p":
                texts = [t.text for t in p.iter() if (t.tag.endswith("}t") or t.tag == "t") and t.text]
                line = "".join(texts).strip()
                if line:
                    paragraphs.append(line)
        return "\n".join(paragraphs)
    except Exception:
        return ""


def extract_text_from_pdf(data: bytes) -> str:
    """
    Extracts text from PDF bytes. Uses pypdf/fitz if installed, otherwise falls back
    to pure-Python PDF content stream + FlateDecode extraction.
    """
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(stream=data, filetype="pdf")
        return "\n".join(page.get_text() for page in doc)
    except Exception:
        pass

    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception:
        pass

    # Pure-Python fallback: scan PDF streams and decode Tj / TJ text operators
    extracted_chunks: List[str] = []
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.DOTALL):
        raw_stream = match.group(1)
        decoded = raw_stream
        try:
            decoded = zlib.decompress(raw_stream)
        except Exception:
            pass
        text_ops = re.findall(rb"\(([^()]*)\)\s*Tj", decoded)
        for op in text_ops:
            extracted_chunks.append(op.decode("latin-1", errors="ignore"))
        tj_arrays = re.findall(rb"\[(.*?)\]\s*TJ", decoded, re.DOTALL)
        for arr in tj_arrays:
            parts = re.findall(rb"\(([^()]*)\)", arr)
            if parts:
                extracted_chunks.append("".join(p.decode("latin-1", errors="ignore") for p in parts))

    if extracted_chunks:
        return "\n".join(extracted_chunks)
    return data.decode("utf-8", errors="ignore")


def extract_requirements_text(filename: str, raw_bytes: bytes) -> str:
    lower = (filename or "").lower()
    if lower.endswith(".docx"):
        text = extract_text_from_docx(raw_bytes)
        if text:
            return text
    if lower.endswith(".pdf"):
        text = extract_text_from_pdf(raw_bytes)
        if text:
            return text
    return raw_bytes.decode("utf-8", errors="ignore")


def _infer_category(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ("auth", "encrypt", "secoc", "secret", "key", "password", "token", "tls", "hash", "sha-")):
        return "Security"
    if any(k in t for k in ("memory", "ram", "heap", "malloc", "buffer", "allocation")):
        return "Performance / Memory"
    if any(k in t for k in ("latency", "millisecond", "ms", "response time", "real-time", "o(n)", "cpu", "frequency", "hz")):
        return "Performance / Real-Time"
    if any(k in t for k in ("scale", "queue", "async", "throughput", "load", "concurrent", "partition")):
        return "Scalability"
    return "Functional"


def _infer_priority(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ("critical", "asil-d", "safety", "emergency", "must never")):
        return "High"
    if any(k in t for k in ("shall", "must", "mandatory", "required")):
        return "High"
    if any(k in t for k in ("should", "recommended")):
        return "Medium"
    return "Low"


def _extract_constraints(text: str) -> Dict[str, Any]:
    constraints: Dict[str, Any] = {}
    latency = re.search(r"(\d+(?:\.\d+)?)\s*(?:ms|milliseconds?)\b", text, re.IGNORECASE)
    if latency:
        constraints["max_latency_ms"] = float(latency.group(1)) if "." in latency.group(1) else int(latency.group(1))

    freq = re.search(r"(\d+(?:\.\d+)?)\s*hz\b", text, re.IGNORECASE)
    if freq:
        constraints["sample_rate_hz"] = float(freq.group(1)) if "." in freq.group(1) else int(freq.group(1))

    ram = re.search(r"(\d+)\s*(?:bytes|kb|mb)\b", text, re.IGNORECASE)
    if ram:
        constraints["memory_limit"] = ram.group(0)

    if re.search(r"\bsecoc\b", text, re.IGNORECASE):
        constraints["auth_protocol"] = "SecOC"
    elif re.search(r"\btls\b|\bjwt\b|\boauth\b|\bmTLS\b", text, re.IGNORECASE):
        constraints["auth_protocol"] = re.search(r"\b(tls|jwt|oauth|mtls)\b", text, re.IGNORECASE).group(1).upper()

    if re.search(r"\bo\(n\)\b|linear time", text, re.IGNORECASE):
        constraints["max_time_complexity"] = "O(N)"
    if re.search(r"zero dynamic|statically pre-allocated|no dynamic.*allocation|forbidden", text, re.IGNORECASE):
        constraints["dynamic_allocation"] = False
    if re.search(r"hardcod(?:e|ed|ing)|hsm|secrets manager", text, re.IGNORECASE):
        constraints["no_hardcoded_secrets"] = True
    if re.search(r"\basync(?:hronous)?\b|non-blocking|queue", text, re.IGNORECASE):
        constraints["async"] = True
    if re.search(r"sha-?256|aes-?\d+", text, re.IGNORECASE):
        constraints["crypto"] = re.search(r"(sha-?256|aes-?\d+)", text, re.IGNORECASE).group(1).upper()

    return constraints


def parse_requirements_text(text_content: str, source_file: Optional[str] = None) -> List[RequirementItem]:
    """
    Parses structured and semi-structured requirement specifications from Markdown,
    plain text, JSON, PDF-extracted text, or DOCX-extracted text.
    """
    if not text_content or not text_content.strip():
        return []

    stripped = text_content.strip()

    # 1. JSON format support
    if stripped.startswith("[") or stripped.startswith("{"):
        try:
            parsed = json.loads(stripped)
            items = parsed if isinstance(parsed, list) else parsed.get("requirements", [])
            reqs: List[RequirementItem] = []
            for idx, item in enumerate(items, start=1):
                if not isinstance(item, dict):
                    continue
                desc = str(item.get("description") or item.get("text") or item.get("title") or "")
                reqs.append(
                    RequirementItem(
                        id=str(item.get("id") or f"REQ-{idx:03d}"),
                        title=str(item.get("title") or f"Requirement {idx}"),
                        category=str(item.get("category") or item.get("type") or _infer_category(desc)),
                        priority=str(item.get("priority") or _infer_priority(desc)).capitalize(),
                        description=desc,
                        constraints=item.get("constraints") or _extract_constraints(desc),
                        source_file=source_file,
                    )
                )
            if reqs:
                return reqs
        except Exception:
            pass

    requirements: List[RequirementItem] = []

    # 2. Markdown / Heading blocks like "### REQ-001: Title" or "REQ-001:" / "REQ-001 -"
    block_pattern = re.compile(r"(?:^|\n)(?:#{1,6}\s*)?(REQ[-_]\d+)(?:\s*[:\-]\s*([^\n]*))?", re.IGNORECASE)
    matches = list(block_pattern.finditer(text_content))

    if matches:
        for i, m in enumerate(matches):
            req_id = m.group(1).upper().replace("_", "-")
            heading_title = (m.group(2) or "").strip()
            start = m.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text_content)
            block_text = text_content[start:end].strip()

            title_field = re.search(r"\*\*Title\*\*\s*:\s*(.+)", block_text, re.IGNORECASE)
            title = title_field.group(1).strip() if title_field else (heading_title or req_id)

            cat_match = re.search(r"\*\*(?:Category|Type)\*\*\s*:\s*(.+)", block_text, re.IGNORECASE)
            category = cat_match.group(1).strip() if cat_match else _infer_category(f"{title} {block_text}")

            prio_match = re.search(r"\*\*Priority\*\*\s*:\s*(.+)", block_text, re.IGNORECASE)
            priority = prio_match.group(1).strip() if prio_match else _infer_priority(block_text)

            desc_match = re.search(r"\*\*Description\*\*\s*:\s*(.+)", block_text, re.IGNORECASE)
            if desc_match:
                description = desc_match.group(1).strip()
            else:
                clean_lines = [
                    ln.strip("-* ").strip()
                    for ln in block_text.splitlines()
                    if ln.strip() and not ln.strip().startswith("**") and not ln.strip().startswith("---")
                ]
                description = " ".join(clean_lines).strip() or heading_title or req_id

            requirements.append(
                RequirementItem(
                    id=req_id,
                    title=title,
                    category=category,
                    priority=priority,
                    description=description,
                    constraints=_extract_constraints(f"{title} {block_text}"),
                    source_file=source_file,
                )
            )
        return requirements

    # 3. Unstructured fallback: extract numbered/bulleted or "shall/must" sentences
    candidate_lines = [ln.strip("-*• \t") for ln in text_content.splitlines() if ln.strip()]
    idx = 1
    for line in candidate_lines:
        clean_line = re.sub(r"^\d+[\.\)]\s*", "", line)
        if len(clean_line) < 15:
            continue
        if re.search(r"\b(shall|must|should|require|ensure|support|encrypt|respond|limit)\b", clean_line, re.IGNORECASE):
            requirements.append(
                RequirementItem(
                    id=f"REQ-{idx:03d}",
                    title=clean_line[:70] + ("..." if len(clean_line) > 70 else ""),
                    category=_infer_category(clean_line),
                    priority=_infer_priority(clean_line),
                    description=clean_line,
                    constraints=_extract_constraints(clean_line),
                    source_file=source_file,
                )
            )
            idx += 1

    return requirements
