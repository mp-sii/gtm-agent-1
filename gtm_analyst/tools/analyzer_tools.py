"""
Analyzer Tools
==============
Tools used by the gtm_analyzer sub-agent.
Implements the full audit checklist from the GTM skill:
tags, triggers, variables, consent, naming, duplicates, orphans.
"""

from .. import shared_state

# ---------------------------------------------------------------------------
# Tag type → human-readable name (from skill §1.2)
# ---------------------------------------------------------------------------
TAG_TYPE_NAMES: dict[str, str] = {
    "googtag": "Google Tag (GA4 / Ads config)",
    "gaawe":   "GA4 Event",
    "ua":      "Universal Analytics (legacy)",
    "awct":    "Google Ads Conversion Tracking",
    "flc":     "Floodlight Counter",
    "fls":     "Floodlight Sales",
    "html":    "Custom HTML",
    "img":     "Custom Image (pixel)",
    "sp":      "Scrollspy",
    "lcl":     "LinkedIn Insight",
    "fbq":     "Meta Pixel",
    "tvcpix":  "TikTok Pixel",
    "messagebus": "Consent Mode signal tag",
}

TRIGGER_TYPE_NAMES: dict[str, str] = {
    "PAGEVIEW":             "Page View",
    "DOM_READY":            "DOM Ready",
    "WINDOW_LOADED":        "Window Loaded",
    "CUSTOM_EVENT":         "Custom Event",
    "CLICK_ALL_ELEMENTS":   "All Elements Click",
    "CLICK_JUST_LINKS":     "Link Click",
    "ELEMENT_VISIBILITY":   "Element Visibility",
    "FORM_SUBMISSION":      "Form Submission",
    "HISTORY_CHANGE":       "History Change",
    "JAVASCRIPT_ERROR":     "JavaScript Error",
    "SCROLL_DEPTH":         "Scroll Depth",
    "TIMER":                "Timer",
    "YOUTUBE_VIDEO":        "YouTube Video",
    "TRIGGER_GROUP":        "Trigger Group",
}

VARIABLE_TYPE_NAMES: dict[str, str] = {
    "v":    "Data Layer Variable",
    "jsm":  "Custom JavaScript",
    "smm":  "Lookup Table",
    "remm": "RegEx Table",
    "c":    "Constant",
    "u":    "URL",
    "k":    "1st-Party Cookie",
    "f":    "HTTP Referrer",
    "j":    "JavaScript Variable",
    "e":    "Auto-Event Variable",
    "vis":  "Visibility",
    "gtes": "Google Tag: Event Settings",
    "gas":  "GA4 Settings (legacy)",
}

NAMING_ANTIPATTERNS = [
    "test", "new", "copy", "old", "backup", "temp",
    "tag", "trigger", "var", "untitled", "draft",
]


def _cv() -> dict | None:
    """Shortcut to containerVersion dict."""
    data = shared_state.get_gtm_data()
    if not data:
        return None
    return data.get("containerVersion", {})


def get_container_statistics() -> str:
    """
    Returns high-level statistics for the loaded GTM container:
    counts of tags, triggers, variables, folders, paused tags,
    and orphan triggers (not referenced by any tag).

    Call this first to get an overview before running deeper checks.
    Returns an error if no GTM file has been loaded yet.
    """
    cv = _cv()
    if cv is None:
        return "No GTM file loaded. Ask the file_reader to load a file first."

    container = cv.get("container", {})
    tags      = cv.get("tag", [])
    triggers  = cv.get("trigger", [])
    variables = cv.get("variable", [])
    folders   = cv.get("folder", [])

    paused = [t for t in tags if t.get("paused", False)]

    # Orphan triggers: have no tag referencing their triggerId
    used_ids: set[str] = set()
    for tag in tags:
        used_ids.update(tag.get("firingTriggerId", []))
        used_ids.update(tag.get("blockingTriggerId", []))
    orphans = [
        tr for tr in triggers
        if tr.get("triggerId") not in used_ids
        and tr.get("type") != "ALWAYS"  # All Pages is structural
    ]

    # Tag distribution by type
    type_dist: dict[str, int] = {}
    for tag in tags:
        t = TAG_TYPE_NAMES.get(tag.get("type", "?"), tag.get("type", "Unknown"))
        type_dist[t] = type_dist.get(t, 0) + 1

    dist_lines = "\n".join(
        f"  {name}: {count}"
        for name, count in sorted(type_dist.items(), key=lambda x: -x[1])
    )

    result = (
        f"Container  : {container.get('name')} ({container.get('publicId')})\n"
        f"Account    : {container.get('accountId')}\n"
        f"Context    : {', '.join(container.get('usageContext', []))}\n\n"
        f"Tags       : {len(tags)}  (paused: {len(paused)})\n"
        f"Triggers   : {len(triggers)}  (orphans: {len(orphans)})\n"
        f"Variables  : {len(variables)}\n"
        f"Folders    : {len(folders)}\n\n"
        f"Tag type distribution:\n{dist_lines}"
    )
    return result


def audit_tags() -> str:
    """
    Audits all tags in the loaded GTM container using the GTM skill checklist:
    - Missing firing triggers
    - Paused tags
    - Legacy Universal Analytics tags
    - Duplicate tags (same type + trigger)
    - Consent status not set
    - tagFiringOption issues
    - Naming convention violations

    Returns a structured finding list grouped by severity.
    """
    cv = _cv()
    if cv is None:
        return "No GTM file loaded."

    tags = cv.get("tag", [])
    findings: dict[str, list[str]] = {"critical": [], "warning": [], "suggestion": []}

    seen: dict[tuple, str] = {}  # (type, frozenset(triggerIds)) → tag name

    for tag in tags:
        name   = tag.get("name", f"tagId:{tag.get('tagId')}")
        ttype  = tag.get("type", "?")
        firing = tag.get("firingTriggerId", [])
        paused = tag.get("paused", False)
        consent_status = (
            tag.get("consent", {}).get("consentStatus", "NOT_SET")
        )
        firing_opt = tag.get("tagFiringOption", "")

        # No firing trigger
        if not firing and not paused:
            findings["warning"].append(
                f"Tag '{name}' has no firing trigger — it will never fire."
            )

        # Paused tags
        if paused:
            findings["suggestion"].append(
                f"Tag '{name}' is paused. Remove if obsolete or document the reason."
            )

        # Legacy UA
        if ttype == "ua":
            findings["critical"].append(
                f"Tag '{name}' is Universal Analytics (sunset). Migrate to GA4."
            )

        # Consent not set for data-processing tag types
        DATA_TAGS = {"gaawe", "googtag", "awct", "flc", "fls", "fbq", "lcl", "tvcpix"}
        if ttype in DATA_TAGS and consent_status == "NOT_SET":
            findings["critical"].append(
                f"Tag '{name}' ({TAG_TYPE_NAMES.get(ttype, ttype)}) "
                "has no consent type set — may fire without user consent (GDPR risk)."
            )

        # Unlimited firing option
        if firing_opt == "unlimited" and ttype in {"gaawe", "ua", "googtag"}:
            findings["warning"].append(
                f"Tag '{name}' uses tagFiringOption=unlimited — "
                "analytics tags should normally use oncePerEvent or oncePerLoad."
            )

        # Duplicate detection
        key = (ttype, frozenset(firing))
        if key in seen:
            findings["critical"].append(
                f"Possible duplicate: '{name}' and '{seen[key]}' share the same "
                f"type ({TAG_TYPE_NAMES.get(ttype, ttype)}) and firing triggers."
            )
        else:
            seen[key] = name

        # Naming convention
        name_lower = name.lower()
        if any(pat in name_lower for pat in NAMING_ANTIPATTERNS):
            findings["suggestion"].append(
                f"Tag '{name}' has a generic name. "
                "Follow convention: [Type] – [Purpose] – [Scope]."
            )

    return _format_findings("Tag Audit", findings)


def audit_triggers() -> str:
    """
    Audits all triggers in the loaded GTM container:
    - Orphan triggers (not used by any tag)
    - Overly broad triggers with no filters
    - Naming convention violations
    - Custom Event triggers (case-sensitivity reminder)

    Returns a structured finding list grouped by severity.
    """
    cv = _cv()
    if cv is None:
        return "No GTM file loaded."

    tags     = cv.get("tag", [])
    triggers = cv.get("trigger", [])
    findings: dict[str, list[str]] = {"critical": [], "warning": [], "suggestion": []}

    # Build used trigger ID set
    used_ids: set[str] = set()
    for tag in tags:
        used_ids.update(tag.get("firingTriggerId", []))
        used_ids.update(tag.get("blockingTriggerId", []))

    for tr in triggers:
        name   = tr.get("name", f"triggerId:{tr.get('triggerId')}")
        ttype  = tr.get("type", "?")
        tid    = tr.get("triggerId", "")
        filters = tr.get("filter", []) + tr.get("autoEventFilter", [])

        # Orphan trigger
        if tid not in used_ids and ttype != "ALWAYS":
            findings["suggestion"].append(
                f"Trigger '{name}' is not used by any tag — consider deleting it."
            )

        # Broad click trigger with no filter
        if ttype in ("CLICK_ALL_ELEMENTS", "CLICK_JUST_LINKS") and not filters:
            findings["warning"].append(
                f"Trigger '{name}' fires on ALL clicks with no filter — "
                "add an element filter (CSS class, ID, or text) to prevent performance issues."
            )

        # Custom Event — note case-sensitivity
        if ttype == "CUSTOM_EVENT":
            findings["suggestion"].append(
                f"Custom Event trigger '{name}': ensure the event name matches "
                "the dataLayer push exactly (case-sensitive)."
            )

        # Naming convention
        name_lower = name.lower()
        if any(pat in name_lower for pat in NAMING_ANTIPATTERNS):
            findings["suggestion"].append(
                f"Trigger '{name}' has a generic name. "
                "Follow convention: [Type] – [Condition]."
            )

    return _format_findings("Trigger Audit", findings)


def audit_variables() -> str:
    """
    Audits all custom variables in the loaded GTM container:
    - Missing default values on Data Layer Variables
    - Naming convention violations
    - Unused variables

    Returns a structured finding list grouped by severity.
    """
    cv = _cv()
    if cv is None:
        return "No GTM file loaded."

    variables = cv.get("variable", [])
    tags      = cv.get("tag", [])
    findings: dict[str, list[str]] = {"critical": [], "warning": [], "suggestion": []}

    # Collect variable names referenced in tags (rough heuristic via JSON dump)
    import json
    tags_json = json.dumps(tags)

    for var in variables:
        name   = var.get("name", f"varId:{var.get('variableId')}")
        vtype  = var.get("type", "?")
        params = var.get("parameter", [])

        # DLV missing default value
        if vtype == "v":
            has_default = any(
                p.get("key") == "setDefaultValue" and p.get("value") == "true"
                for p in params
            )
            if not has_default:
                findings["warning"].append(
                    f"Data Layer Variable '{name}' has no default value — "
                    "set a default to avoid 'undefined' poisoning tags."
                )

        # Unused variable (name not found anywhere in tag JSON)
        if f'"{name}"' not in tags_json and f"'{name}'" not in tags_json:
            findings["suggestion"].append(
                f"Variable '{name}' does not appear to be referenced by any tag — "
                "consider removing it to keep the container clean."
            )

        # Naming convention
        name_lower = name.lower()
        if any(pat in name_lower for pat in NAMING_ANTIPATTERNS):
            findings["suggestion"].append(
                f"Variable '{name}' has a generic name. "
                "Use prefixes: DLV –, JS –, Const –, URL –, Cookie –."
            )

    return _format_findings("Variable Audit", findings)


def audit_consent() -> str:
    """
    Checks the Google Consent Mode v2 configuration:
    - Whether a consent initialisation tag exists
    - Default consent state in container settings
    - Tags that process personal data but lack consent configuration

    Returns a structured finding list grouped by severity.
    """
    cv = _cv()
    if cv is None:
        return "No GTM file loaded."

    tags            = cv.get("tag", [])
    consent_settings = cv.get("consentSettings", {})
    findings: dict[str, list[str]] = {"critical": [], "warning": [], "suggestion": []}

    # Check for consent initialisation / CMP tag
    consent_init_tags = [
        t for t in tags
        if "consent" in t.get("name", "").lower()
        or t.get("type") == "messagebus"
    ]

    if not consent_init_tags:
        findings["critical"].append(
            "No Consent Mode initialisation tag found. "
            "Google Consent Mode v2 requires a tag that sets default consent states "
            "before any analytics or advertising tags fire."
        )

    # Check default consent state
    default_consent = consent_settings.get("consentStatus", "NOT_SET")
    if default_consent == "NOT_SET":
        findings["warning"].append(
            "Container-level default consent state is NOT_SET. "
            "Set default consent to 'denied' for ad_storage and analytics_storage "
            "until user grants consent."
        )

    # Tags without consent configured
    DATA_TAGS = {"gaawe", "googtag", "awct", "flc", "fls", "fbq", "lcl", "tvcpix", "ua"}
    for tag in tags:
        ttype = tag.get("type", "")
        name  = tag.get("name", "")
        consent_status = tag.get("consent", {}).get("consentStatus", "NOT_SET")
        if ttype in DATA_TAGS and consent_status == "NOT_SET":
            findings["critical"].append(
                f"Tag '{name}' processes personal data but has no "
                "consent type assigned — GDPR violation risk."
            )

    return _format_findings("Consent Audit", findings)


def run_full_audit() -> str:
    """
    Runs the complete GTM audit: statistics, tags, triggers, variables,
    and consent checks. Saves a summary to shared state for the report agent.

    Returns a combined audit report string with all findings.
    """
    cv = _cv()
    if cv is None:
        return "No GTM file loaded. Ask the file_reader to load a file first."

    stats   = get_container_statistics()
    tags    = audit_tags()
    trigs   = audit_triggers()
    varbs   = audit_variables()
    consent = audit_consent()

    combined = (
        "=" * 60 + "\n"
        "FULL GTM AUDIT RESULTS\n"
        "=" * 60 + "\n\n"
        + stats + "\n\n"
        + tags + "\n\n"
        + trigs + "\n\n"
        + varbs + "\n\n"
        + consent
    )

    # Save to shared state for the report agent
    shared_state.set_analysis({"summary": combined})
    return combined


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _format_findings(section: str, findings: dict[str, list[str]]) -> str:
    lines = [f"── {section} ──"]
    total = sum(len(v) for v in findings.values())
    lines.append(f"Total findings: {total}")
    lines.append("")

    icons = {"critical": "🔴 CRITICAL", "warning": "⚠️  WARNING", "suggestion": "💡 SUGGESTION"}
    for level in ("critical", "warning", "suggestion"):
        items = findings[level]
        lines.append(f"{icons[level]} ({len(items)})")
        if items:
            for item in items:
                lines.append(f"  • {item}")
        else:
            lines.append("  None")
        lines.append("")

    return "\n".join(lines)
