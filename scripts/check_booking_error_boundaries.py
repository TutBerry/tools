"""Reject text-based classification of booking exceptions in the HTTP layer."""
import ast
from pathlib import Path

root = Path(__file__).resolve().parents[1]
for path in (root / "tutberry").glob("api_*.py"):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if not isinstance(node, ast.Compare):
            continue
        if any(isinstance(op, (ast.In, ast.NotIn)) for op in node.ops):
            for operand in node.comparators:
                if any(
                    isinstance(child, ast.Call)
                    and isinstance(child.func, ast.Name)
                    and child.func.id == "str"
                    and any(isinstance(arg, ast.Name) and arg.id in {"exc", "error"} for arg in child.args)
                    for child in ast.walk(operand)
                ):
                    raise SystemExit(f"{path.name}:{node.lineno}: classify exceptions by type")
print("Booking error boundaries: OK")
