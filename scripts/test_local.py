"""Run actual DB tests on dedicated idea_p1_test; never modifies other databases."""
import os
import subprocess
import sys
from scripts.local_environment import configure

if __name__ == "__main__":
    configure("idea_p1_test")
    os.environ["TEST_DATABASE_URL"] = os.environ["DATABASE_URL"]
    os.environ["REDIS_URL"] = "redis://127.0.0.1:56379/1"
    raise SystemExit(subprocess.call([sys.executable, "-m", "pytest", *sys.argv[1:]]))
