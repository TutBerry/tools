"""Check static imports in the independent domain contexts and service layer."""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTEXTS = {"booking", "listing", "payment", "events"}
FORBIDDEN = {"django", "rest_framework", "redis", "pika", "aio_pika", "psycopg", "psycopg2"}


def imports(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield node.lineno, alias.name
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                prefix = "tutberry.domain." if node.level == 1 else "tutberry."
                if node.module:
                    yield node.lineno, prefix + node.module
                else:
                    for alias in node.names:
                        yield node.lineno, prefix + alias.name
            elif node.module:
                if node.module == "tutberry.domain":
                    for alias in node.names:
                        yield node.lineno, node.module + "." + alias.name
                else:
                    yield node.lineno, node.module


def violations(source, context):
    for line, module in imports(ast.parse(source)):
        parts = module.split(".")
        if parts[0] in FORBIDDEN:
            yield line, module
        elif parts[0] == "tutberry":
            if len(parts) < 3 or parts[1] != "domain":
                yield line, module
            elif parts[2] != context and parts[2] != "events":
                yield line, module


def main():
    errors = []
    domain = ROOT / "tutberry" / "domain"
    for path in sorted(domain.glob("*.py")):
        if path.stem == "__init__":
            continue
        if path.stem not in CONTEXTS:
            errors.append(f"{path.name}: declare context before adding a module")
        for line, module in violations(path.read_text(encoding="utf-8"), path.stem):
            errors.append(f"{path.name}:{line}: forbidden domain dependency {module}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Domain context boundaries: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
