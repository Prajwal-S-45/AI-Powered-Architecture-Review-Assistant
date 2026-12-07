import ast
import json
import os
import re
import sys
from typing import Dict, Any, List


def detect_language(filename: str) -> str:
    lower = (filename or "").lower()
    if lower.endswith(".py"):
        return "python"
    if lower.endswith(".c") or lower.endswith(".h"):
        return "c"
    if lower.endswith((".cpp", ".cc", ".cxx", ".hpp")):
        return "cpp"
    if lower.endswith(".java"):
        return "java"
    if lower.endswith((".js", ".jsx")):
        return "javascript"
    if lower.endswith((".ts", ".tsx")):
        return "typescript"
    return "text"


def _parse_python_ast(content: str) -> Dict[str, Any]:
    functions: List[Dict[str, Any]] = []
    imports: List[str] = []
    loops: List[Dict[str, Any]] = []
    calls: List[Dict[str, Any]] = []

    try:
        tree = ast.parse(content)
    except SyntaxError:
        return {"functions": [], "imports": [], "loops": [], "calls": [], "ast_parsed": False}

    def _max_loop_depth(node: ast.AST, depth: int = 0) -> int:
        best = depth
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.For, ast.AsyncFor, ast.While)):
                best = max(best, _max_loop_depth(child, depth + 1))
            else:
                best = max(best, _max_loop_depth(child, depth))
        return best

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            end_line = getattr(node, "end_lineno", node.lineno)
            loop_depth = _max_loop_depth(node)
            functions.append({
                "name": node.name,
                "start_line": node.lineno,
                "end_line": end_line,
                "lines": end_line - node.lineno + 1,
                "max_loop_depth": loop_depth,
                "args": [a.arg for a in node.args.args],
            })
        elif isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
            loops.append({"line": node.lineno, "type": type(node).__name__})
        elif isinstance(node, ast.Call):
            call_name = ""
            if isinstance(node.func, ast.Name):
                call_name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                val_name = node.func.value.id if isinstance(node.func.value, ast.Name) else ""
                call_name = f"{val_name}.{node.func.attr}".lstrip(".")
            if call_name:
                calls.append({"name": call_name, "line": node.lineno})

    return {
        "functions": functions,
        "imports": sorted(set(imports)),
        "loops": loops,
        "calls": calls,
        "ast_parsed": True,
    }


def _parse_c_like(content: str) -> Dict[str, Any]:
    lines = content.splitlines()
    functions: List[Dict[str, Any]] = []
    imports: List[str] = []
    loops: List[Dict[str, Any]] = []
    calls: List[Dict[str, Any]] = []

    func_pattern = re.compile(
        r"^(?:(?:public|private|protected|static|inline|virtual|extern|const|async)\s+)*"
        r"[\w:<>\[\]\*&]+\s+([A-Za-z_]\w*)\s*\(([^;{}]*)\)\s*(?:\{|$)"
    )
    js_func_pattern = re.compile(r"^(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_]\w*)\s*\(([^)]*)\)")

    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped.startswith(("//", "/*", "*")):
            i += 1
            continue
        if stripped.startswith("#include") or stripped.startswith("import "):
            imports.append(stripped)

        m = func_pattern.match(stripped) or js_func_pattern.match(stripped)
        if m and m.group(1) not in ("if", "for", "while", "switch", "catch"):
            fname = m.group(1)
            start_line = i + 1
            brace_balance = stripped.count("{") - stripped.count("}")
            j = i
            if "{" not in stripped and j + 1 < len(lines) and "{" in lines[j + 1]:
                j += 1
                brace_balance += lines[j].count("{") - lines[j].count("}")
            while brace_balance > 0 and j + 1 < len(lines):
                j += 1
                brace_balance += lines[j].count("{") - lines[j].count("}")
            end_line = j + 1
            body = "\n".join(lines[i:j + 1])
            loop_count = len(re.findall(r"\b(for|while)\s*\(", body))
            functions.append({
                "name": fname,
                "start_line": start_line,
                "end_line": end_line,
                "lines": end_line - start_line + 1,
                "max_loop_depth": _estimate_brace_loop_depth(body),
                "loop_count": loop_count,
            })
        if re.search(r"\b(for|while)\s*\(", stripped):
            loops.append({"line": i + 1, "type": "loop"})
        for cm in re.finditer(r"\b([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)?)\s*\(", stripped):
            cname = cm.group(1)
            if cname not in ("if", "for", "while", "switch", "return", "sizeof"):
                calls.append({"name": cname, "line": i + 1})
        i += 1

    return {
        "functions": functions,
        "imports": sorted(set(imports)),
        "loops": loops,
        "calls": calls,
        "ast_parsed": False,
    }


def _estimate_brace_loop_depth(body: str) -> int:
    max_depth = 0
    loop_stack: List[int] = []
    brace_depth = 0
    for line in body.splitlines():
        if re.search(r"\b(for|while)\s*\(", line):
            loop_stack.append(brace_depth)
            max_depth = max(max_depth, len(loop_stack))
        brace_depth += line.count("{") - line.count("}")
        while loop_stack and brace_depth <= loop_stack[-1]:
            loop_stack.pop()
    return max_depth


def parse_source_code(filename: str, content: str) -> Dict[str, Any]:
    """Parses source code into structured symbols, functions, loops, imports, and calls."""
    language = detect_language(filename)
    if language == "python":
        parsed = _parse_python_ast(content)
    else:
        parsed = _parse_c_like(content)

    parsed["filename"] = filename
    parsed["language"] = language
    parsed["lines_of_code"] = len(content.splitlines())
    return parsed


def main() -> None:
    target = sys.argv[1] if len(sys.argv) > 1 else None
    if target and os.path.exists(target):
        with open(target, "r", encoding="utf-8", errors="ignore") as f:
            data = parse_source_code(os.path.basename(target), f.read())
        print(json.dumps(data, indent=2))
    else:
        print(json.dumps({"status": "code_parser_ready", "supported": ["python", "c", "cpp", "java", "javascript", "typescript"]}))


if __name__ == "__main__":
    main()
