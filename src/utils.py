import hashlib, json
from typing import Any

def stable_hash(obj: Any) -> str:
    serialized = json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(serialized).hexdigest()

def coalesce(*vals):
    for v in vals:
        if v not in (None, "", []):
            return v
    return None

def normalize_nit(nit: str | None) -> str:
    """Return an uppercase alphanumeric-only NIT for robust comparisons."""
    if not nit:
        return ""
    return "".join(ch for ch in str(nit) if ch.isalnum()).upper()
