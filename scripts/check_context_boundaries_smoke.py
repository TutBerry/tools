"""Verify the boundary checker rejects deliberate imports in a disposable checkout."""
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
checker = root / "scripts/check_context_boundaries.py"
target = root / "tutberry/domain/booking.py"
original = target.read_text(encoding="utf-8")
subprocess.run([sys.executable, str(checker)], check=True)
for statement in ("from tutberry.domain.payment import Payment", "from django.db import models"):
    try:
        target.write_text(original + "\n" + statement + "\n", encoding="utf-8")
        result = subprocess.run([sys.executable, str(checker)], capture_output=True, text=True)
        if result.returncode != 1 or "forbidden domain dependency" not in result.stderr:
            raise SystemExit(f"Boundary violation was not detected: {statement}")
        print(result.stderr.strip())
    finally:
        target.write_text(original, encoding="utf-8")
subprocess.run([sys.executable, str(checker)], check=True)
print("Two deliberate boundary violations detected; original source restored.")
