import subprocess, sys, tempfile, secrets, os
from pathlib import Path

bin = Path(r"C:\Program Files\PostgreSQL\14\bin")
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)
    pwd = secrets.token_urlsafe()
    (path / "pw").write_text(pwd)

    def run(name, *args):
        subprocess.run(
            [str(bin / (name + ".exe")), "-D", str(path / "cluster"), *args], check=True
        )

    run(
        "initdb",
        "-U",
        "runner",
        "-A",
        "scram-sha-256",
        "--pwfile=" + str(path / "pw"),
        "-E",
        "UTF8",
        "--locale=C",
    )
    run("pg_ctl", "-l", str(path / "log"), "-o", "-p 55721 -h 127.0.0.1", "-w", "start")
    try:
        subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "--tb=short"],
            env=dict(
                os.environ,
                TEST_DB=f"postgresql://runner:{pwd}@127.0.0.1:55721/postgres",
            ),
            check=True,
        )
    finally:
        run("pg_ctl", "-w", "stop")
