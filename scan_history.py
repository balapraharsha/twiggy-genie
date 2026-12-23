"""Read-only pattern scan. Prints paths only. Complements manual review."""

import subprocess, re


def git(*args):
    return subprocess.check_output(["git", *args])


patterns = rb"(?:-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|(?:gh[pousr]_|github_pat_|gsk_|sk-proj-)[a-zA-Z0-9_-]{20,}|AKIA[0-9A-Z]{16}|eyJ[\w-]{12,}\.[\w-]{10,}\.[\w-]{10,}|postgres(?:ql)?://[^:\s]+:[^@\s]+@(?!localhost|127\.0\.0\.1)|(?:JWT_SECRET|LLM_KEY|VERCEL_TOKEN)\s*=\s*[\w-]{12,})"
from pathlib import Path

issues = set()
objects = {}
for line in git("rev-list", "--objects", "--all").decode().splitlines():
    oid, _, path = line.partition(" ")
    objects[oid] = path or oid
# Batch read reachable objects, including commit messages, without printing content.
from io import BytesIO

data = BytesIO(
    subprocess.check_output(
        ["git", "cat-file", "--batch"], input=("\n".join(objects) + "\n").encode()
    )
)
blobs = 0
for oid, path in objects.items():
    digest, kind, size = data.readline().decode().split()
    assert digest == oid
    body = data.read(int(size))
    assert data.read(1) == b"\n"
    if kind == "tree":
        continue
    blobs += kind == "blob"
    if re.search(patterns, body):
        issues.add(path)
for rev in git("rev-list", "--all").decode().splitlines():
    for path in git("ls-tree", "--name-only", "-r", rev).decode().splitlines():
        if Path(path).name in (".env", ".key", ".env.local", ".env.production"):
            issues.add(path)
paths = set(
    git("ls-files", "--cached", "--others", "--exclude-standard").decode().splitlines()
)
paths.update(str(path) for path in Path(".").glob("*.log"))
for path in paths:
    if Path(path).is_file() and re.search(patterns, Path(path).read_bytes()):
        issues.add(path)
print(
    "Historical blobs",
    blobs,
    "working files including root logs",
    len(paths),
    "flagged paths",
    sorted(issues),
)
if issues:
    raise SystemExit(1)
