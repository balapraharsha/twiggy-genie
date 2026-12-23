"""Read-only pattern scan. Prints paths only. Complements manual review."""

import subprocess, re


def git(*args):
    return subprocess.check_output(["git", *args])


patterns = rb"(?:-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|(?:gh[pousr]_|github_pat_|gsk_|sk-proj-)[a-zA-Z0-9_-]{20,}|AKIA[0-9A-Z]{16}|eyJ[\w-]{12,}\.[\w-]{10,}\.[\w-]{10,}|postgres(?:ql)?://[^:\s]+:[^@\s]+@(?!localhost|127\.0\.0\.1)|(?:JWT_SECRET|LLM_KEY|VERCEL_TOKEN)\s*=\s*[\w-]{12,})"
seen = set()
issues = set()
for rev in git("rev-list", "--all").decode().splitlines():
    if re.search(patterns, git("cat-file", "commit", rev)):
        issues.add("commit " + rev)
    for line in git("ls-tree", "-r", rev).decode().splitlines():
        spec, path = line.split("\t", 1)
        oid = spec.split()[-1]
        if oid in seen:
            continue
        seen.add(oid)
        if path in (".env", ".key", ".env.local") or re.search(
            patterns, git("cat-file", "blob", oid)
        ):
            issues.add(path)
print("Unique blobs scanned", len(seen), "flagged paths", sorted(issues))
if issues:
    raise SystemExit(1)
