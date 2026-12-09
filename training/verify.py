"""Offline verification of SENSUS SFT v1.1, package v1.3."""
import hashlib
import json
from pathlib import Path
EXPECTED = "901bb013950c832c471fc2f9d3eaf9c912f6084b5655d9a3a4cbd29c472509e4"
folder = Path(__file__).resolve().parent
expected_files = {"train.jsonl", "README.md", "TRAINING.md", "recipe.json", "LICENSE", "LICENSE-CODE", "verify.py", "manifest.json"}
checks = {}
try:
    for line in (folder / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        if name in checks or name not in expected_files:
            raise ValueError("Unexpected or repeated checksum entry")
        checks[name] = digest
    if set(checks) != expected_files:
        raise ValueError("Release checksum inventory differs")
    for name, digest in checks.items():
        path = folder / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("Release entry must be a regular file: " + name)
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Release fingerprint differs: " + name)
    manifest = json.loads((folder / "manifest.json").read_text())
    if manifest["training_sha256"] != EXPECTED or manifest["training_conversations"] != 1015:
        raise ValueError("Training identity differs")
    if set(manifest["files"]) != expected_files - {"manifest.json"}:
        raise ValueError("Manifest inventory differs")
    for name, info in manifest["files"].items():
        raw = (folder / name).read_bytes()
        if info["sha256"] != checks[name] or info["bytes"] != len(raw):
            raise ValueError("Manifest metadata differs: " + name)
    raw = (folder / "train.jsonl").read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED:
        raise ValueError("Training fingerprint differs")
    rows = [json.loads(line) for line in raw.splitlines()]
    if len(rows) != 1015 or len({json.dumps(row, sort_keys=True) for row in rows}) != 1015:
        raise ValueError("Expected 1015 unique conversations")
    for row in rows:
        messages = row["messages"]
        if set(row) != {"messages"} or [m["role"] for m in messages] != ["system", "user", "assistant"]:
            raise ValueError("Conversation structure differs")
        if any(set(m) != {"role", "content"} or not isinstance(m["content"], str) or not m["content"].strip() for m in messages):
            raise ValueError("Conversation message differs")
except (OSError, ValueError, KeyError, TypeError) as error:
    raise SystemExit("Verification failed: " + str(error))
print("Verified: 1015 conversations; all release files match manifest and checksums")
print(EXPECTED)
print("Checksums verify consistency; obtain the release through the official website or its named mirror.")
