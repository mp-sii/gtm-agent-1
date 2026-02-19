"""
Shared State Module
===================
Simple in-memory store so the file_reader, analyzer,
and report_maker sub-agents can all access the same GTM data
without re-reading the file on every call.
"""

_state: dict = {
    "gtm_data": None,       # Parsed GTM JSON dict
    "filename": None,       # Path that was loaded
    "analysis": None,       # Results from analyzer
    "author": {
        "name": None,
        "title": None,
        "email": None,
    },
}


def set_gtm_data(filename: str, data: dict) -> None:
    _state["gtm_data"] = data
    _state["filename"] = filename


def get_gtm_data() -> dict | None:
    return _state["gtm_data"]


def get_filename() -> str | None:
    return _state["filename"]


def set_analysis(results: dict) -> None:
    _state["analysis"] = results


def get_analysis() -> dict | None:
    return _state["analysis"]


def set_author(name: str, title: str, email: str) -> None:
    _state["author"] = {"name": name, "title": title, "email": email}


def get_author() -> dict:
    return _state["author"]
