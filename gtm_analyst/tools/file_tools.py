"""
File Tools
==========
Tools used by the file_reader sub-agent.
Handles discovering and loading GTM JSON export files.
"""

import json
from pathlib import Path
from .. import shared_state


def list_gtm_files(directory: str = ".") -> str:
    """
    Lists all JSON files in the given directory that could be GTM exports.

    Args:
        directory: Folder path to search. Defaults to current working directory.

    Returns:
        A plain-text list of found JSON files with their sizes,
        or a message if none are found.
    """
    path = Path(directory)
    if not path.exists():
        return f"Directory '{directory}' does not exist."

    files = sorted(path.glob("*.json"))
    if not files:
        return f"No JSON files found in '{directory}'."

    lines = [f"Found {len(files)} JSON file(s) in '{directory}':"]
    for i, f in enumerate(files, 1):
        kb = f.stat().st_size / 1024
        lines.append(f"  {i}. {f.name}  ({kb:.1f} KB)")
    return "\n".join(lines)


def load_gtm_file(filepath: str) -> str:
    """
    Reads and validates a GTM container JSON export file, then stores it
    in shared state so other agents can access it without re-reading.

    Args:
        filepath: Full or relative path to the GTM JSON file.

    Returns:
        A summary card of the container (name, ID, counts) on success,
        or a descriptive error message on failure.
    """
    path = Path(filepath)
    if not path.exists():
        return (
            f"File not found: '{filepath}'.\n"
            "Use list_gtm_files() to see available files."
        )

    try:
        with open(path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
    except json.JSONDecodeError as exc:
        return f"Invalid JSON in '{filepath}': {exc}"

    # Validate it looks like a GTM export
    cv = raw.get("containerVersion")
    if not cv:
        return (
            f"'{filepath}' does not look like a GTM export "
            "(missing 'containerVersion' key)."
        )

    container = cv.get("container", {})
    name       = container.get("name", "Unknown")
    public_id  = container.get("publicId", "Unknown")
    account_id = container.get("accountId", "Unknown")
    contexts   = ", ".join(container.get("usageContext", ["Unknown"]))
    export_ts  = raw.get("exportTime", "Unknown")

    tags      = cv.get("tag", [])
    triggers  = cv.get("trigger", [])
    variables = cv.get("variable", [])
    folders   = cv.get("folder", [])

    # Persist to shared state
    shared_state.set_gtm_data(str(path), raw)

    summary = (
        f"GTM file loaded: {path.name}\n\n"  # ← removed ✅
        f"Container : {name}\n"
        f"ID        : {public_id}\n"
        f"Account   : {account_id}\n"
        f"Context   : {contexts}\n"
        f"Exported  : {export_ts}\n\n"
        f"Tags      : {len(tags)}\n"
        f"Triggers  : {len(triggers)}\n"
        f"Variables : {len(variables)}\n"
        f"Folders   : {len(folders)}\n\n"
        "The file is now loaded and ready for analysis."
    )
    return summary
