"""Run Gunicorn with a readiness-first drain before graceful termination."""
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

DRAIN_FILE = Path("/tmp/tutberry-draining")


def main():
    DRAIN_FILE.unlink(missing_ok=True)
    child = subprocess.Popen(
        [sys.executable, "-m", "gunicorn", "--graceful-timeout", "30",
         "tutberry.wsgi:application", "--bind", "0.0.0.0:8080", "--access-logfile", "-"]
    )
    stopping = False

    def stop(signum, frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        while child.poll() is None and not stopping:
            time.sleep(0.1)
        if stopping and child.poll() is None:
            DRAIN_FILE.touch()
            time.sleep(3)
            child.terminate()
            try:
                child.wait(timeout=32)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
        return child.wait()
    finally:
        DRAIN_FILE.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
