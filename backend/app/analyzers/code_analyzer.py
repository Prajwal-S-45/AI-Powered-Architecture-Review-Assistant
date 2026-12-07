import re
from typing import List, Dict, Any, Optional
from app.models.schemas import CodeFileAnalysis, FindingItem, RequirementItem
from app.parsers.code_parser import parse_source_code


def _find_enclosing_function(functions: List[Dict[str, Any]], line_no: int) -> str:
    for fn in functions:
        if fn["start_line"] <= line_no <= fn["end_line"]:
            return fn["name"]
    return "module_scope"


def _match_requirement(requirements: Optional[List[RequirementItem]], keywords: List[str], constraint_keys: List[str] = None) -> Optional[str]:
    if not requirements:
        return None
    constraint_keys = constraint_keys or []
    for req in requirements:
        for ck in constraint_keys:
            if ck in (req.constraints or {}):
                return req.id
        hay = f"{req.title} {req.description} {req.category}".lower()
        if any(kw in hay for kw in keywords):
            return req.id
    return None


def _build_dynamic_refactor(filename: str, language: str, content: str, findings: List[FindingItem], functions: List[Dict[str, Any]]) -> str:
    if not findings:
        return f"// No critical CPU, RAM, or Security anti-patterns detected in {filename}.\n// Existing implementation meets baseline static checks."

    lines_out: List[str] = [
        f"// TARGETED OPTIMIZATION & REMEDIATION PLAN FOR {filename} ({language.upper()})",
        f"// Detected {len(findings)} finding(s) across {', '.join(sorted(set(f.category for f in findings)))}",
        "",
    ]

    categories = {f.category for f in findings}
    primary_fn = functions[0]["name"] if functions else "critical_handler"

    if language in ("c", "cpp"):
        if "Security" in categories:
            lines_out.extend([
                "// [Security Fix] Remove hardcoded secrets; load keys from HSM / AWS Secrets Manager",
                "#include <stdlib.h>",
                "const char* get_diagnostic_key(void) {",
                '    return getenv("ECU_DIAGNOSTIC_KEY"); // Retrieved securely at runtime',
                "}",
                "",
            ])
        if "RAM" in categories:
            lines_out.extend([
                "// [RAM Fix] Replace dynamic malloc() in control loop with bounded static storage",
                "#define MAX_PREALLOCATED_ITEMS 64",
                "static float g_static_work_buffer[MAX_PREALLOCATED_ITEMS];",
                "",
            ])
        if "CPU" in categories or "RAM" in categories:
            lines_out.extend([
                f"// [CPU O(N) & Static RAM Refactor] {primary_fn}",
                f"void {primary_fn}_Optimized(const float* input_values, int count) {{",
                "    if (!input_values || count <= 0 || count > MAX_PREALLOCATED_ITEMS) return;",
                "",
                "    // Single-pass O(N) processing without nested loops or heap allocations",
                "    for (int i = 0; i < count; i++) {",
                "        g_static_work_buffer[i] = input_values[i];",
                "    }",
                "}",
            ])
    elif language == "python":
        if "Security" in categories:
            lines_out.extend([
                "# [Security Fix] Load secrets from environment/AWS Secrets Manager & authenticate payloads",
                "import os, hmac, hashlib, asyncio",
                "",
                "SECRET_KEY = os.environ.get('GATEWAY_HMAC_KEY', '').encode('utf-8')",
                "",
            ])
        lines_out.extend([
            f"# [Performance / Async Refactor] {primary_fn}",
            f"async def {primary_fn}_optimized(payload: bytes, queue: 'asyncio.Queue') -> bool:",
            "    if SECRET_KEY:",
            "        mac = hmac.new(SECRET_KEY, payload, hashlib.sha256).hexdigest()",
            "        frame = payload + b'|MAC:' + mac.encode('utf-8')",
            "    else:",
            "        frame = payload",
            "    # Non-blocking enqueue replaces synchronous sleep/blocking socket calls",
            "    await queue.put(frame)",
            "    return True",
        ])
    else:
        lines_out.extend([
            f"// [Refactored Template] {primary_fn} ({language})",
            "// 1. Replace nested O(N^2) loops with Map/Set lookups for O(N) complexity.",
            "// 2. Externalize hardcoded credentials to environment / AWS Secrets Manager.",
            "// 3. Replace blocking I/O and unbounded allocations with bounded streaming buffers.",
        ])

    return "\n".join(lines_out)


def analyze_source_code(
    filename: str,
    content: str,
    requirements: Optional[List[RequirementItem]] = None,
) -> CodeFileAnalysis:
    """
    Performs AST-aware and line-accurate static analysis on C, C++, Python, Java,
    and JS/TS source code files for CPU, RAM, Security, Performance, and Code Quality risks.
    """
    parsed = parse_source_code(filename, content)
    language = parsed["language"]
    functions = parsed["functions"]
    lines = content.splitlines()
    loc = len(lines)
    findings: List[FindingItem] = []
    counter: Dict[str, int] = {}

    def next_id(prefix: str) -> str:
        counter[prefix] = counter.get(prefix, 0) + 1
        return f"{prefix}-{counter[prefix]:03d}"

    # 1. CPU: Nested loops (O(N^2) or higher) per function
    reported_cpu_lines = set()
    for fn in functions:
        if fn.get("max_loop_depth", 0) >= 2:
            line_no = fn["start_line"]
            reported_cpu_lines.add(line_no)
            depth = fn["max_loop_depth"]
            complexity_label = f"O(N^{depth})"
            snippet = lines[line_no - 1].strip() if 0 < line_no <= loc else fn["name"]
            findings.append(
                FindingItem(
                    id=next_id("CPU"),
                    category="CPU",
                    severity="High" if depth == 2 else "Critical",
                    title=f"High Time Complexity {complexity_label} Nested Loops in {fn['name']}()",
                    description=f"Function '{fn['name']}' contains {depth}-level nested loops, causing {complexity_label} CPU scaling under load.",
                    affected_component=f"{filename}:{fn['name']}",
                    related_requirement=_match_requirement(requirements, ["o(n)", "linear", "cpu", "latency", "slip"], ["max_time_complexity", "max_latency_ms"]),
                    evidence=f"Line {line_no}: {snippet}",
                    recommendation="Refactor nested iteration using hash/index lookup or precomputed single-pass arrays to achieve O(N).",
                    confidence=0.94,
                    line_number=line_no,
                    code_snippet=snippet,
                )
            )

    # 2. RAM / Memory: Dynamic allocation & unfreed memory & whole-file loads
    malloc_lines: List[int] = []
    free_present = any(re.search(r"\b(free|delete)\b", ln) for ln in lines)
    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "#", "/*", "*")):
            continue
        if re.search(r"\b(malloc|calloc|realloc)\s*\(", line) or (language in ("cpp", "java") and re.search(r"\bnew\s+[A-Z]\w*\[", line)):
            malloc_lines.append(idx)
            fn_name = _find_enclosing_function(functions, idx)
            findings.append(
                FindingItem(
                    id=next_id("RAM"),
                    category="RAM",
                    severity="High",
                    title="Dynamic Heap Allocation in Processing Path",
                    description=f"Dynamic allocation detected in '{fn_name}()', risking heap fragmentation and non-deterministic latency.",
                    affected_component=f"{filename}:{fn_name}",
                    related_requirement=_match_requirement(requirements, ["memory", "ram", "heap", "static", "allocation"], ["dynamic_allocation", "memory_limit"]),
                    evidence=f"Line {idx}: {stripped}",
                    recommendation="Replace dynamic heap allocation with statically pre-allocated or bounded stack buffers.",
                    confidence=0.92,
                    line_number=idx,
                    code_snippet=stripped,
                )
            )
        elif re.search(r"\.read\(\)|\.readlines\(\)|readAllBytes\(", line):
            fn_name = _find_enclosing_function(functions, idx)
            findings.append(
                FindingItem(
                    id=next_id("RAM"),
                    category="RAM",
                    severity="Medium",
                    title="Entire-File / Unbounded Memory Load",
                    description=f"'{fn_name}()' loads an entire stream/file into RAM at once, scaling memory linearly with input size.",
                    affected_component=f"{filename}:{fn_name}",
                    related_requirement=_match_requirement(requirements, ["memory", "ram", "buffer"], ["memory_limit"]),
                    evidence=f"Line {idx}: {stripped}",
                    recommendation="Switch to chunked streaming or bounded iterator processing.",
                    confidence=0.87,
                    line_number=idx,
                    code_snippet=stripped,
                )
            )

    if language in ("c", "cpp") and malloc_lines and not free_present:
        first_line = malloc_lines[0]
        fn_name = _find_enclosing_function(functions, first_line)
        findings.append(
            FindingItem(
                id=next_id("RAM"),
                category="RAM",
                severity="Critical",
                title="Potential Memory Leak (Allocation Without free())",
                description=f"Heap memory allocated at line {first_line} has no corresponding free() in {filename}, causing unbounded RAM growth.",
                affected_component=f"{filename}:{fn_name}",
                related_requirement=_match_requirement(requirements, ["memory", "leak", "heap", "allocation"], ["dynamic_allocation"]),
                evidence=f"Line {first_line}: {lines[first_line - 1].strip()} (no free() found in module)",
                recommendation="Eliminate heap allocation with static buffers or ensure deterministic free() on every exit path.",
                confidence=0.96,
                line_number=first_line,
                code_snippet=lines[first_line - 1].strip(),
            )
        )

    # 3. Security: Hardcoded secrets, unsafe APIs, injection, weak crypto, unauthenticated transmission
    secret_pattern = re.compile(
        r"""(?:const\s+char\s*\*|char\s+\w+\[\]|let|const|var|final\s+String)?\s*\b([A-Za-z_]*(?:SECRET|PASSWORD|PASSWD|API_KEY|ACCESS_KEY|TOKEN|DIAGNOSTIC_KEY|PRIVATE_KEY)[A-Za-z_]*)\s*=\s*['"]([^'"]{4,})['"]""",
        re.IGNORECASE,
    )
    unsafe_c_pattern = re.compile(r"\b(strcpy|strcat|sprintf|gets|vsprintf)\s*\(")
    injection_pattern = re.compile(r"\b(eval|exec|os\.system|pickle\.loads)\s*\(|subprocess\.\w+\([^)]*shell\s*=\s*True")
    weak_crypto_pattern = re.compile(r"\b(hashlib\.md5|hashlib\.sha1|DES|RC4)\b", re.IGNORECASE)

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "#", "/*", "*")):
            continue
        fn_name = _find_enclosing_function(functions, idx)

        sm = secret_pattern.search(line)
        if sm:
            findings.append(
                FindingItem(
                    id=next_id("SEC"),
                    category="Security",
                    severity="Critical",
                    title=f"Hardcoded Credential / Secret ({sm.group(1)})",
                    description=f"Plaintext secret '{sm.group(1)}' is embedded directly in source code.",
                    affected_component=f"{filename}:{fn_name}",
                    related_requirement=_match_requirement(requirements, ["hardcoded", "secret", "key", "hsm", "credential"], ["no_hardcoded_secrets"]),
                    evidence=f"Line {idx}: {stripped}",
                    recommendation="Move secrets to AWS Secrets Manager, environment variables, or a hardware HSM.",
                    confidence=0.98,
                    line_number=idx,
                    code_snippet=stripped,
                )
            )

        um = unsafe_c_pattern.search(line)
        if um:
            findings.append(
                FindingItem(
                    id=next_id("SEC"),
                    category="Security",
                    severity="High",
                    title=f"Unsafe Buffer Function {um.group(1)}()",
                    description=f"Unbounded string/buffer operation '{um.group(1)}()' risks stack or heap buffer overflow.",
                    affected_component=f"{filename}:{fn_name}",
                    related_requirement=_match_requirement(requirements, ["security", "overflow", "safety"]),
                    evidence=f"Line {idx}: {stripped}",
                    recommendation="Use bounded alternatives (strncpy, snprintf, fgets) with explicit buffer sizes.",
                    confidence=0.93,
                    line_number=idx,
                    code_snippet=stripped,
                )
            )

        im = injection_pattern.search(line)
        if im:
            findings.append(
                FindingItem(
                    id=next_id("SEC"),
                    category="Security",
                    severity="Critical",
                    title="Code / Command Injection Risk",
                    description=f"Dangerous dynamic execution or shell invocation detected in '{fn_name}()'.",
                    affected_component=f"{filename}:{fn_name}",
                    related_requirement=_match_requirement(requirements, ["security", "input", "validation"]),
                    evidence=f"Line {idx}: {stripped}",
                    recommendation="Avoid eval/exec/shell=True; use parameterized APIs and strict allowlist validation.",
                    confidence=0.95,
                    line_number=idx,
                    code_snippet=stripped,
                )
            )

        wm = weak_crypto_pattern.search(line)
        if wm:
            findings.append(
                FindingItem(
                    id=next_id("SEC"),
                    category="Security",
                    severity="Medium",
                    title=f"Weak Cryptographic Algorithm ({wm.group(1)})",
                    description="Legacy hash or cipher detected; vulnerable to collision or brute-force attacks.",
                    affected_component=f"{filename}:{fn_name}",
                    related_requirement=_match_requirement(requirements, ["encrypt", "hash", "sha", "crypto"], ["crypto"]),
                    evidence=f"Line {idx}: {stripped}",
                    recommendation="Upgrade to SHA-256/SHA-3 or AES-GCM authenticated encryption.",
                    confidence=0.90,
                    line_number=idx,
                    code_snippet=stripped,
                )
            )

        if re.search(r"\bsock\.sendto\(|socket\.socket\(", line) and not re.search(r"ssl|tls|hmac|secoc|encrypt", content, re.IGNORECASE):
            findings.append(
                FindingItem(
                    id=next_id("SEC"),
                    category="Security",
                    severity="High",
                    title="Unauthenticated / Unencrypted Network or Bus Transmission",
                    description=f"Raw socket transmission in '{fn_name}()' has no SecOC, HMAC, or TLS authentication.",
                    affected_component=f"{filename}:{fn_name}",
                    related_requirement=_match_requirement(requirements, ["secoc", "auth", "encrypt", "can"], ["auth_protocol"]),
                    evidence=f"Line {idx}: {stripped}",
                    recommendation="Wrap payloads with SecOC MAC headers, HMAC-SHA256, or TLS mutual authentication.",
                    confidence=0.91,
                    line_number=idx,
                    code_snippet=stripped,
                )
            )

    # 4. Performance: Blocking sleep & synchronous I/O
    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "#", "/*", "*")):
            continue
        fn_name = _find_enclosing_function(functions, idx)
        sleep_match = re.search(r"\b(?:time\.sleep|sleep|usleep|Thread\.sleep)\s*\(\s*([0-9.]+)\s*\)", line)
        if sleep_match:
            findings.append(
                FindingItem(
                    id=next_id("PERF"),
                    category="Performance",
                    severity="High",
                    title=f"Blocking Delay ({sleep_match.group(0)}) in Execution Path",
                    description=f"Synchronous sleep in '{fn_name}()' stalls the thread and threatens real-time latency budgets.",
                    affected_component=f"{filename}:{fn_name}",
                    related_requirement=_match_requirement(requirements, ["latency", "respond", "50", "blocking", "async"], ["max_latency_ms", "async"]),
                    evidence=f"Line {idx}: {stripped}",
                    recommendation="Replace blocking sleep/wait with non-blocking timers, event queues, or async callbacks.",
                    confidence=0.93,
                    line_number=idx,
                    code_snippet=stripped,
                )
            )

    # 5. Code Quality: Overly long functions (> 60 lines)
    for fn in functions:
        if fn.get("lines", 0) > 60:
            findings.append(
                FindingItem(
                    id=next_id("QUAL"),
                    category="CodeQuality",
                    severity="Low",
                    title=f"Large Function '{fn['name']}()' ({fn['lines']} lines)",
                    description="Long functions reduce modularity, testability, and static verification clarity.",
                    affected_component=f"{filename}:{fn['name']}",
                    related_requirement=None,
                    evidence=f"Lines {fn['start_line']}-{fn['end_line']} ({fn['lines']} LOC)",
                    recommendation="Decompose into smaller single-responsibility helper functions.",
                    confidence=0.85,
                    line_number=fn["start_line"],
                )
            )

    max_depth = max((fn.get("max_loop_depth", 0) for fn in functions), default=0)
    if max_depth >= 3:
        complexity_score = f"Critical (O(N^{max_depth}))"
    elif max_depth == 2:
        complexity_score = "High (O(N^2))"
    elif max_depth == 1:
        complexity_score = "Moderate (O(N))"
    else:
        complexity_score = "Low (O(1))"

    optimized_snippet = _build_dynamic_refactor(filename, language, content, findings, functions)

    return CodeFileAnalysis(
        filename=filename,
        language=language,
        lines_of_code=loc,
        complexity_score=complexity_score,
        findings_count=len(findings),
        findings=findings,
        optimized_code_snippet=optimized_snippet,
        functions=functions,
    )
