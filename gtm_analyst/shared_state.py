import json
from pathlib import Path

_STATE_FILE = Path(".gtm_audit_state.json")

def _load() -> dict:
    if _STATE_FILE.exists():
        try:
            return json.loads(_STATE_FILE.read_text(encoding="utf-8"))  # ← add encoding
        except Exception:
            pass
    return {"gtm_data": None, "filename": None, "analysis": None,
            "author": {"name": None, "title": None, "email": None}}

def _save(state: dict) -> None:
    _STATE_FILE.write_text(                        # ← add encoding here too
        json.dumps(state, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

def set_gtm_data(filename: str, data: dict) -> None:
    s = _load(); s["gtm_data"] = data; s["filename"] = filename; _save(s)

def get_gtm_data() -> dict | None:
    return _load().get("gtm_data")

def get_filename() -> str | None:
    return _load().get("filename")

def set_analysis(results: dict) -> None:
    s = _load(); s["analysis"] = results; _save(s)

def get_analysis() -> dict | None:
    return _load().get("analysis")

def set_author(name: str, title: str, email: str) -> None:
    s = _load(); s["author"] = {"name": name, "title": title, "email": email}; _save(s)

def get_author() -> dict:
    return _load().get("author", {})