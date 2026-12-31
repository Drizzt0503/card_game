"""Scan every repository Python file and verify imports in fresh interpreters.

Run with all optional requirements installed for a complete runtime audit.
No gameplay or training runs when modules are imported.
"""
from __future__ import annotations

import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OPTIONAL = {"numpy", "gymnasium", "pettingzoo"}
PLAY_LAYERS = ("src.cli", "src.agent_api", "src.ai_agent")


def _files(root):
    return sorted([root / "run_game.py", *(
        path for folder in ("src", "tests", "tools")
        for path in (root / folder).rglob("*.py")
        if "__pycache__" not in path.parts
    )])


def _module(root, path):
    parts = path.relative_to(root).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def _package(root, path):
    mod = _module(root, path)
    return mod if path.name == "__init__.py" else mod.rpartition(".")[0]


def _references(root, path, tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for name in node.names:
                yield node.lineno, name.name, None
        elif isinstance(node, ast.ImportFrom):
            target = node.module or ""
            if node.level:
                target = importlib.util.resolve_name("." * node.level + target, _package(root, path))
            for name in node.names:
                yield node.lineno, target, name.name


def _is_internal(name):
    return name.split(".")[0] in {"src", "tools", "tests"}


def _is_in(name, prefix):
    return name == prefix or name.startswith(prefix + ".")


def _violation(module, dependency):
    if any(_is_in(module, p) for p in PLAY_LAYERS):
        if _is_in(dependency, "src.rl") or _is_in(dependency, "src.agents"):
            return "gameplay/inference must not depend on training or legacy agents"
        library = dependency.split(".")[0]
        if library in OPTIONAL:
            numeric = (module == "src.agent_api.numpy_observation"
                       or _is_in(module, "src.ai_agent.rl_based"))
            if not (library == "numpy" and numeric):
                return "only numerical inference/layout may import NumPy; no training frameworks"
    if _is_in(module, "src") and not any(_is_in(module, p) for p in
            (*PLAY_LAYERS, "src.rl", "src.agents")):
        if any(_is_in(dependency, p) for p in
                (*PLAY_LAYERS, "src.rl", "src.agents")):
            return "game rules/core must not depend on agents or training frontends"
    return None


def _cycles(graph):
    """Strongly connected explicit-import groups, including deferred imports."""
    reach = {}
    for start in graph:
        visited, stack = set(), [start]
        while stack:
            for target in graph[stack.pop()]:
                if target not in visited:
                    visited.add(target)
                    stack.append(target)
        reach[start] = visited
    groups = {tuple(sorted({node, *(target for target in reach[node]
                                   if node in reach[target])}))
              for node in graph}
    return [list(group) for group in sorted(groups) if len(group) > 1]


IMPORT_WORKER = r"""
import importlib
import importlib.util
import json
import sys
payload=json.loads(sys.argv[1])
mod,path=payload["module"],payload["path"]
if mod.startswith("tests."):
    # unittest discover -s tests adds the fixture directory to sys.path.
    from pathlib import Path
    sys.path.insert(0,str(Path(path).parent))
    importlib.import_module(Path(path).stem)
else:
    importlib.import_module(mod)
for name,symbol in payload["refs"]:
    target=importlib.import_module(name)
    if symbol and symbol!="*" and not hasattr(target,symbol):
        # A package may legitimately load its submodule.
        importlib.import_module(name+"."+symbol)
"""


def _runtime_job(item):
    path, module, refs = item
    payload = {"module": module, "path": str(path), "refs": refs}
    try:
        r = subprocess.run([sys.executable, "-B", "-c", IMPORT_WORKER, json.dumps(payload)],
                           cwd=ROOT, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        return {"path": str(path.relative_to(ROOT)), "error": "Fresh-process import timed out"}
    if r.returncode:
        return {"path": str(path.relative_to(ROOT)), "error": r.stderr[-2000:]}
    return None


def audit(*, runtime=True, workers=6):
    files = _files(ROOT)
    indexed = {_module(ROOT, p) for p in files}
    indexed |= {"tools", "tests"}
    errors = []
    jobs = []
    source_graph = {name: set() for name in indexed if _is_in(name, "src")}
    external = set()
    refs_count = internal_count = 0
    for path in files:
        module = _module(ROOT, path)
        try:
            text = path.read_text(encoding="utf-8")
            tree = ast.parse(text, filename=str(path))
            compile(tree, str(path), "exec")
            references = list(_references(ROOT, path, tree))
        except (SyntaxError, ImportError, ValueError) as exc:
            errors.append({"path": str(path.relative_to(ROOT)), "error": str(exc)})
            continue
        local_refs = set()
        for line, dependency, symbol in references:
            refs_count += 1
            if _is_internal(dependency):
                internal_count += 1
                if module in source_graph and dependency in source_graph and module != dependency:
                    source_graph[module].add(dependency)
                if dependency not in indexed:
                    errors.append({"path": str(path.relative_to(ROOT)), "line": line,
                                   "error": f"Unknown repository import: {dependency}"})
                if dependency != "tests" and not dependency.startswith("tests."):
                    local_refs.add((dependency, symbol))
            elif module.startswith("tests.") and "tests." + dependency in indexed:
                # Fixtures are imported by their bare module name under discover.
                internal_count += 1
                local_refs.add((dependency, symbol))
            elif dependency.split(".")[0] not in sys.stdlib_module_names:
                external.add(dependency.split(".")[0])
            violation = _violation(module, dependency)
            if violation:
                errors.append({"path": str(path.relative_to(ROOT)), "line": line,
                               "error": f"{dependency}: {violation}"})
        jobs.append((path, module, sorted(local_refs, key=lambda pair: (pair[0], pair[1] or ""))))
    declared = set()
    for line in (ROOT / "requirements-rl.txt").read_text().splitlines():
        match = re.match(r"^([A-Za-z0-9_-]+)", line.strip())
        if match:
            declared.add(match.group(1).replace("-", "_"))
    for dependency in sorted(external - declared):
        errors.append({"error": f"Third-party import is not declared: {dependency}"})
    runtime_count = 0
    if runtime:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for result in pool.map(_runtime_job, jobs):
                runtime_count += 1
                if result:
                    errors.append(result)
    return {"python_files": len(files), "source_modules": sum(p.relative_to(ROOT).parts[0] == "src" for p in files),
            "import_references": refs_count, "internal_import_references": internal_count,
            "source_import_edges": sum(len(edges) for edges in source_graph.values()),
            "explicit_import_cycles": _cycles(source_graph),
            "external_dependencies": sorted(external), "undeclared_dependencies": sorted(external - declared),
            "fresh_import_checks": runtime_count, "errors": errors}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--static-only", action="store_true")
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args(argv)
    if args.workers < 1:
        parser.error("workers must be positive")
    result = audit(runtime=not args.static_only, workers=args.workers)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(bool(result["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
