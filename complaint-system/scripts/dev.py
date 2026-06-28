#!/usr/bin/env python3
"""Cross-platform developer orchestrator for the Complaint Management System.

Works on Windows, macOS and Linux (it is the "bash/Python equivalent" of the
PowerShell scripts). Commands:

    python scripts/dev.py check            # check prerequisites, print guidance
    python scripts/dev.py setup            # create .venv and install everything
    python scripts/dev.py initdb           # create the PostgreSQL DB/role/schemas
    python scripts/dev.py start [--reload] # run all microservices (Ctrl+C stops)
    python scripts/dev.py test             # run each service's test suite

No third-party packages are required to run this file itself.
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
COMMON = ROOT / "libs" / "common"
INIT_SQL = ROOT / "infra" / "sql" / "01_init_database.sql"
IS_WINDOWS = os.name == "nt"

# (name, package, port) — mirrors libs/common/src/cs_common/constants.py
SERVICES: list[tuple[str, str, int]] = [
    ("gateway", "gateway", 8000),
    ("auth-service", "auth_service", 8001),
    ("rag-service", "rag_service", 8002),
    ("conversation-service", "conversation_service", 8003),
    ("complaint-service", "complaint_service", 8004),
    ("geo-priority-service", "geo_priority_service", 8005),
    ("notification-service", "notification_service", 8006),
]


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def venv_python() -> Path:
    return VENV / ("Scripts" if IS_WINDOWS else "bin") / ("python.exe" if IS_WINDOWS else "python")


def port_open(port: int, host: str = "127.0.0.1", timeout: float = 0.6) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        return sock.connect_ex((host, port)) == 0


def find_psql() -> str | None:
    found = shutil.which("psql")
    if found:
        return found
    if IS_WINDOWS:
        base = Path(r"C:\Program Files\PostgreSQL")
        if base.is_dir():
            versions = sorted(
                (d for d in base.iterdir() if d.is_dir()),
                key=lambda d: d.name,
                reverse=True,
            )
            for version_dir in versions:
                candidate = version_dir / "bin" / "psql.exe"
                if candidate.exists():
                    return str(candidate)
    return None


def service_dir(name: str) -> Path:
    return ROOT / "services" / name


def color(text: str, code: str) -> str:
    if IS_WINDOWS and not os.environ.get("WT_SESSION"):
        return text  # avoid garbled output in legacy consoles
    return f"\033[{code}m{text}\033[0m"


def ok(text: str) -> str:
    return color(text, "32")


def warn(text: str) -> str:
    return color(text, "33")


def fail(text: str) -> str:
    return color(text, "31")


# --------------------------------------------------------------------------- #
# commands
# --------------------------------------------------------------------------- #
def cmd_check(_: argparse.Namespace) -> int:
    print("Prerequisite check")
    print("==================")

    py = sys.version_info
    py_ok = py >= (3, 11)
    print(f"  Python {py.major}.{py.minor}.{py.micro:<6} "
          + (ok("OK") if py_ok else fail("NEEDS >= 3.11")))

    venv_state = ok("present") if venv_python().exists() else warn("missing (run: setup)")
    print(f"  Virtualenv (.venv)   {venv_state}")

    psql = find_psql()
    print(f"  psql                 " + (ok(psql) if psql else warn("not found on PATH")))

    pg = port_open(5432)
    print(f"  PostgreSQL :5432     " + (ok("listening") if pg else warn("not listening")))

    rd = port_open(6379)
    print(f"  Redis :6379          " + (ok("listening") if rd else warn("not listening")))

    print()
    if not pg:
        print(warn("PostgreSQL is not reachable on :5432."))
        print("    Install from https://www.postgresql.org/download/ and start the service,")
        print("    then create the app database:  python scripts/dev.py initdb")
    if not rd:
        print(warn("Redis is not reachable on :6379."))
        print("    Windows: install Memurai (https://www.memurai.com/get-memurai) — a native,")
        print("    Redis-compatible service. Alternatively use Redis on WSL2 Ubuntu.")
    print()
    print("Services boot even if Postgres/Redis are down — they report 'degraded' on")
    print("GET /health/ready until both are available.")
    return 0


def _run(cmd: list[str], **kwargs) -> int:
    print(ok("$ ") + " ".join(str(c) for c in cmd))
    return subprocess.run(cmd, **kwargs).returncode


def cmd_setup(_: argparse.Namespace) -> int:
    if sys.version_info < (3, 11):
        print(fail("Python 3.11+ is required."))
        return 1

    if not venv_python().exists():
        print("Creating virtual environment at .venv ...")
        if _run([sys.executable, "-m", "venv", str(VENV)]) != 0:
            return 1

    py = str(venv_python())
    if _run([py, "-m", "pip", "install", "--upgrade", "pip"]) != 0:
        return 1

    print("\nInstalling shared library (cs_common, editable) ...")
    if _run([py, "-m", "pip", "install", "-e", str(COMMON)]) != 0:
        return 1

    print("\nInstalling per-service dependencies ...")
    for name, _pkg, _port in SERVICES:
        req = service_dir(name) / "requirements.txt"
        if req.exists():
            if _run([py, "-m", "pip", "install", "-r", str(req)]) != 0:
                return 1

    dev_req = ROOT / "requirements-dev.txt"
    if dev_req.exists():
        print("\nInstalling dev/test dependencies ...")
        if _run([py, "-m", "pip", "install", "-r", str(dev_req)]) != 0:
            return 1

    _copy_env_files()

    print(ok("\nSetup complete."))
    print("Next:")
    print("  1) Edit .env (and per-service .env) — set secrets/keys.")
    print("  2) Create the database:   python scripts/dev.py initdb")
    print("  3) Start everything:      python scripts/dev.py start --reload")
    return 0


def _copy_env_files() -> None:
    print("\nCreating .env files from examples (existing files are kept) ...")
    pairs = [(ROOT / ".env.example", ROOT / ".env")]
    for name, _pkg, _port in SERVICES:
        pairs.append((service_dir(name) / ".env.example", service_dir(name) / ".env"))
    for example, target in pairs:
        if example.exists() and not target.exists():
            target.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
            print(f"  created {target.relative_to(ROOT)}")


def cmd_initdb(_: argparse.Namespace) -> int:
    psql = find_psql()
    if not psql:
        print(fail("psql not found. Install PostgreSQL or add its bin/ folder to PATH."))
        return 1
    if not INIT_SQL.exists():
        print(fail(f"Missing SQL file: {INIT_SQL}"))
        return 1
    print("Running database bootstrap as the 'postgres' superuser.")
    print("You will be prompted for the postgres password you set during install.\n")
    cmd = [psql, "-U", "postgres", "-h", "localhost", "-v", "ON_ERROR_STOP=1", "-f", str(INIT_SQL)]
    return _run(cmd)


def cmd_start(args: argparse.Namespace) -> int:
    if not venv_python().exists():
        print(fail("Virtualenv not found. Run:  python scripts/dev.py setup"))
        return 1

    # Friendly prerequisite warnings (non-fatal).
    if not port_open(5432):
        print(warn("Warning: PostgreSQL (:5432) not reachable — services will report degraded."))
    if not port_open(6379):
        print(warn("Warning: Redis (:6379) not reachable — services will report degraded."))

    py = str(venv_python())
    procs: list[tuple[str, subprocess.Popen]] = []
    print(f"\nStarting {len(SERVICES)} services (reload={'on' if args.reload else 'off'}). "
          "Press Ctrl+C to stop all.\n")
    try:
        for name, package, port in SERVICES:
            env = dict(os.environ)
            # Put the service package on the import path for this process.
            env["PYTHONPATH"] = str(service_dir(name)) + os.pathsep + env.get("PYTHONPATH", "")
            cmd = [py, "-m", "uvicorn", f"{package}.main:app",
                   "--host", "0.0.0.0", "--port", str(port)]
            if args.reload:
                cmd += ["--reload"]
            print(ok(f"  -> {name:<22} http://localhost:{port}"))
            procs.append((name, subprocess.Popen(cmd, env=env)))

        print(ok("\nGateway:        http://localhost:8000"))
        print(ok("Gateway docs:   http://localhost:8000/docs"))
        print(ok("Readiness:      http://localhost:8000/health/ready\n"))

        # Block until interrupted.
        for _name, proc in procs:
            proc.wait()
    except KeyboardInterrupt:
        print("\nShutting down services ...")
    finally:
        for name, proc in procs:
            if proc.poll() is None:
                proc.terminate()
        for name, proc in procs:
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
    return 0


def cmd_migrate(_: argparse.Namespace) -> int:
    """Run `alembic upgrade head` for every service that has migrations."""
    if not venv_python().exists():
        print(fail("Virtualenv not found. Run:  python scripts/dev.py setup"))
        return 1
    py = str(venv_python())
    ran = False
    for name, _pkg, _port in SERVICES:
        svc_dir = service_dir(name)
        if not (svc_dir / "alembic.ini").exists():
            continue
        ran = True
        env = dict(os.environ)
        env["PYTHONPATH"] = str(svc_dir) + os.pathsep + env.get("PYTHONPATH", "")
        print(color(f"\n=== migrating {name} ===", "36"))
        rc = subprocess.run([py, "-m", "alembic", "upgrade", "head"], cwd=str(svc_dir), env=env).returncode
        if rc != 0:
            print(fail(f"Migration failed for {name}."))
            return rc
    if not ran:
        print("No services have migrations yet.")
    else:
        print(ok("\nMigrations applied."))
    return 0


def cmd_seed(_: argparse.Namespace) -> int:
    """Seed the auth-service (organizations, admin, officers)."""
    if not venv_python().exists():
        print(fail("Virtualenv not found. Run:  python scripts/dev.py setup"))
        return 1
    svc_dir = service_dir("auth-service")
    env = dict(os.environ)
    env["PYTHONPATH"] = str(svc_dir) + os.pathsep + env.get("PYTHONPATH", "")
    print(color("Seeding auth-service ...", "36"))
    return subprocess.run([str(venv_python()), "-m", "auth_service.seed"], env=env).returncode


def cmd_seed_kb(_: argparse.Namespace) -> int:
    """Load the per-organization seed KB documents (auth-service must be running)."""
    if not venv_python().exists():
        print(fail("Virtualenv not found. Run:  python scripts/dev.py setup"))
        return 1
    svc_dir = service_dir("rag-service")
    env = dict(os.environ)
    env["PYTHONPATH"] = str(svc_dir) + os.pathsep + env.get("PYTHONPATH", "")
    print(color("Seeding knowledge base (auth-service must be running) ...", "36"))
    return subprocess.run([str(venv_python()), "-m", "rag_service.seed_kb"], env=env).returncode


def cmd_test(_: argparse.Namespace) -> int:
    if not venv_python().exists():
        print(fail("Virtualenv not found. Run:  python scripts/dev.py setup"))
        return 1
    py = str(venv_python())
    failures: list[str] = []
    for name, _package, _port in SERVICES:
        tests = service_dir(name) / "tests"
        if not tests.exists():
            continue
        env = dict(os.environ)
        env["PYTHONPATH"] = str(service_dir(name)) + os.pathsep + env.get("PYTHONPATH", "")
        print(color(f"\n=== {name} ===", "36"))
        rc = subprocess.run([py, "-m", "pytest", str(tests), "-q"], env=env).returncode
        if rc != 0:
            failures.append(name)
    print()
    if failures:
        print(fail(f"Tests failed: {', '.join(failures)}"))
        return 1
    print(ok("All service tests passed."))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Complaint System dev orchestrator")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="check prerequisites")
    sub.add_parser("setup", help="create .venv and install everything")
    sub.add_parser("initdb", help="create the PostgreSQL database/role/schemas")
    sub.add_parser("migrate", help="apply Alembic migrations for all services")
    sub.add_parser("seed", help="seed the auth-service (orgs, admin, officers)")
    sub.add_parser("seed-kb", help="load per-org seed KB documents into rag (auth-service running)")
    start = sub.add_parser("start", help="run all microservices")
    start.add_argument("--reload", action="store_true", help="enable auto-reload (dev)")
    sub.add_parser("test", help="run each service's tests")

    args = parser.parse_args()
    handlers = {
        "check": cmd_check,
        "setup": cmd_setup,
        "initdb": cmd_initdb,
        "migrate": cmd_migrate,
        "seed": cmd_seed,
        "seed-kb": cmd_seed_kb,
        "start": cmd_start,
        "test": cmd_test,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
