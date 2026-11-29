"""
TamilVision AI - Local Pre-Commit CI & Quality Gate Runner
Runs all quality, typing, regression, and test gates locally before pushing to git.
"""

import os
import subprocess
import sys
import time

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
repo_root = os.path.dirname(project_root)
frontend_dir = os.path.join(repo_root, "mozhi-ai-main", "frontend")
backend_venv_python = os.path.join(repo_root, "mozhi-ai-main", "backend", ".venv", "Scripts", "python.exe")
if not os.path.exists(backend_venv_python):
    backend_venv_python = sys.executable


def run_stage(title: str, cmd: list, cwd: str = None) -> float:
    print(f"\n>>> Running Stage: {title}...")
    t0 = time.perf_counter()
    res = subprocess.run(cmd, cwd=cwd or project_root, capture_output=True, text=True)
    duration = time.perf_counter() - t0
    if res.returncode != 0:
        print(f"[FAILED] {title} failed with exit code {res.returncode}")
        print("--- Output ---")
        print(res.stdout)
        print(res.stderr)
        sys.exit(1)
    else:
        print(f"[PASSED] {title} completed successfully in {duration:.2f}s")
    return duration


def main():
    print("=" * 70)
    print("TamilVision AI - Local CI Quality Assurance Pipeline")
    print("=" * 70)
    total_start = time.perf_counter()

    # Stage 1: Python syntax compile check
    run_stage(
        "Python Syntax Compilation",
        [backend_venv_python, "-m", "compileall", "-q", project_root]
    )

    # Stage 2: Frontend static typing (tsc)
    if os.path.exists(os.path.join(frontend_dir, "package.json")):
        run_stage(
            "Frontend TypeScript Typecheck (tsc -b)",
            ["cmd.exe", "/c", "npx", "tsc", "-b"],
            cwd=frontend_dir
        )

    # Stage 3: Regression Threshold Gate
    run_stage(
        "Regression Threshold Gate (Latency, Parity, Vocab, Corpus)",
        [backend_venv_python, os.path.join(project_root, "scripts", "regression_gate.py")]
    )

    # Stage 4: Comprehensive Test Suite (PyTest)
    run_stage(
        "Automated Test Suite (38 tests)",
        [backend_venv_python, "-m", "pytest", os.path.join(project_root, "tests"), "-v"]
    )

    total_time = time.perf_counter() - total_start
    print("\n" + "=" * 70)
    print(f"[CI PASSED] All Quality Gates & Test Suites Verified in {total_time:.2f}s!")
    print("=" * 70)


if __name__ == "__main__":
    main()
