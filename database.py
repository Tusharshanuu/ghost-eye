"""
GHOST-EYE — database module.

Saves completed investigations to MongoDB if MONGODB_URI is set,
otherwise falls back to local JSON files in ./investigations/.

The app works either way — no MongoDB dependency required for local use.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


LOCAL_DIR = Path(__file__).parent / "investigations"


def _slugify(text: str) -> str:
    text = re.sub(r"[^a-zA-Z0-9]+", "_", text.strip().lower())
    return text[:60].strip("_") or "investigation"


def _record(target: str, report: str, findings: dict[str, Any]) -> dict[str, Any]:
    return {
        "target":     target,
        "timestamp":  datetime.now(timezone.utc).isoformat(),
        "report":     report,
        "findings":   findings,
    }


# ---------------------------------------------------------------------------
# MongoDB path
# ---------------------------------------------------------------------------

def _save_mongo(rec: dict[str, Any]) -> str | None:
    uri = os.getenv("MONGODB_URI", "").strip()
    if not uri:
        return None
    try:
        from pymongo import MongoClient

        client = MongoClient(uri, serverSelectionTimeoutMS=4000)
        # Trigger a connection to fail fast
        client.admin.command("ping")
        db = client["ghost_eye"]
        result = db["investigations"].insert_one(rec)
        return f"mongo://ghost_eye.investigations/{result.inserted_id}"
    except Exception as e:
        print(f"[database] MongoDB save failed: {e}")
        return None


# ---------------------------------------------------------------------------
# Local-file fallback
# ---------------------------------------------------------------------------

def _save_local(rec: dict[str, Any]) -> str:
    LOCAL_DIR.mkdir(parents=True, exist_ok=True)
    fname = (
        f"{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
        f"__{_slugify(rec['target'])}.json"
    )
    path = LOCAL_DIR / fname
    path.write_text(json.dumps(rec, indent=2, default=str), encoding="utf-8")
    return str(path)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def save_investigation(target: str, report: str, findings: dict[str, Any]) -> str:
    """
    Save an investigation. Tries MongoDB first, falls back to local JSON.
    Returns a location string ('mongo://...' or a file path).
    """
    rec = _record(target, report, findings)

    mongo_location = _save_mongo(rec)
    if mongo_location:
        return mongo_location

    return _save_local(rec)


def list_recent(limit: int = 20) -> list[dict[str, Any]]:
    """List recent investigations from whichever backend is active."""
    uri = os.getenv("MONGODB_URI", "").strip()
    if uri:
        try:
            from pymongo import MongoClient
            client = MongoClient(uri, serverSelectionTimeoutMS=4000)
            client.admin.command("ping")
            db = client["ghost_eye"]
            cursor = (
                db["investigations"]
                .find({}, {"target": 1, "timestamp": 1})
                .sort("timestamp", -1)
                .limit(limit)
            )
            return [{"target": d["target"], "timestamp": d["timestamp"]} for d in cursor]
        except Exception as e:
            print(f"[database] MongoDB list failed: {e}")

    # Local fallback
    if not LOCAL_DIR.exists():
        return []
    files = sorted(LOCAL_DIR.glob("*.json"), reverse=True)[:limit]
    out = []
    for f in files:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            out.append({"target": data.get("target"), "timestamp": data.get("timestamp")})
        except Exception:
            continue
    return out
