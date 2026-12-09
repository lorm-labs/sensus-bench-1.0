"""Offline verification of the SENSUS Bench v1 evaluation kit."""
import hashlib
import json
from pathlib import Path
folder = Path(__file__).resolve().parent
checks = {}
try:
    for line in (folder / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        if name in checks:
            raise ValueError("Repeated checksum entry")
        checks[name] = digest
    manifest = json.loads((folder / "manifest.json").read_text())
    if set(checks) != set(manifest["files"]) | {"manifest.json"}:
        raise ValueError("Release checksum inventory differs")
    for name, digest in checks.items():
        path = folder / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("Release entry must be a regular file: " + name)
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Release fingerprint differs: " + name)
        if name in manifest["files"] and manifest["files"][name]["bytes"] != len(raw):
            raise ValueError("Manifest metadata differs: " + name)
    rows = [json.loads(l) for l in (folder / "eval.jsonl").read_text().splitlines()]
    if len(rows) != 76 or len({r["id"] for r in rows}) != 76:
        raise ValueError("Expected 76 evaluation cases")
except (OSError, ValueError, KeyError, TypeError) as error:
    raise SystemExit("Verification failed: " + str(error))
print("Verified: 76 evaluation cases; all release files match manifest and checksums")
