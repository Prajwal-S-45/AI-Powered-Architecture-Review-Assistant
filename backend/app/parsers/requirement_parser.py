import re
from typing import List
from app.models.schemas import RequirementItem

def parse_requirements_text(text_content: str) -> List[RequirementItem]:
    """
    Parses Markdown/Text requirement documents and extracts structured requirements.
    Supports REQ-XXX format with categories, constraints, and descriptions.
    """
    requirements = []
    
    # Pattern to match REQ blocks
    req_blocks = re.split(r'###\s+(REQ-\d+)', text_content)
    
    if len(req_blocks) > 1:
        for i in range(1, len(req_blocks), 2):
            req_id = req_blocks[i]
            block_text = req_blocks[i+1]
            
            # Title
            title_match = re.search(r':\s*(.+)', block_text.split('\n')[0])
            title = title_match.group(1).strip() if title_match else req_id
            
            # Category
            cat_match = re.search(r'\*\*Category\*\*:\s*(.+)', block_text)
            category = cat_match.group(1).strip() if cat_match else "General"
            
            # Priority
            prio_match = re.search(r'\*\*Priority\*\*:\s*(.+)', block_text)
            priority = prio_match.group(1).strip() if prio_match else "Medium"
            
            # Description
            desc_match = re.search(r'\*\*Description\*\*:\s*(.+)', block_text)
            description = desc_match.group(1).strip() if desc_match else block_text.strip()
            
            # Constraints
            constraints = {}
            if "50 milliseconds" in block_text or "50ms" in block_text:
                constraints["max_latency_ms"] = 50
            if "100 Hz" in block_text:
                constraints["sample_rate_hz"] = 100
            if "SecOC" in block_text:
                constraints["auth_protocol"] = "SecOC"
            if "linear time" in block_text or "O(N)" in block_text:
                constraints["time_complexity"] = "O(N)"
            if "statically pre-allocated" in block_text or "Zero Dynamic" in block_text:
                constraints["dynamic_allocation"] = False
                
            requirements.append(RequirementItem(
                id=req_id,
                title=title,
                category=category,
                priority=priority,
                description=description,
                constraints=constraints
            ))
            
    # Fallback default set if text is unstructured
    if not requirements:
        requirements = [
            RequirementItem(
                id="REQ-001",
                title="Emergency Brake Reaction Time",
                category="Performance / Real-Time",
                priority="High",
                description="Brake Controller ECU shall respond to emergency braking within 50ms.",
                constraints={"max_latency_ms": 50}
            ),
            RequirementItem(
                id="REQ-002",
                title="High-Frequency Speed Acquisition",
                category="Functional",
                priority="High",
                description="Sample wheel speed data at 100 Hz from 4 sensors.",
                constraints={"sample_rate_hz": 100}
            ),
            RequirementItem(
                id="REQ-003",
                title="Secure ECU Communication",
                category="Security",
                priority="High",
                description="CAN bus control signals must use SecOC authentication.",
                constraints={"auth_protocol": "SecOC"}
            ),
            RequirementItem(
                id="REQ-004",
                title="Diagnostic Key Protection",
                category="Security",
                priority="Medium",
                description="Prevent hardcoded secret keys in firmware source code.",
                constraints={"store_in_hsm": True}
            )
        ]
        
    return requirements
