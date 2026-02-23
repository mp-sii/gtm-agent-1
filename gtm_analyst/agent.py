"""
GTM Analyst Agent
=================
Entry point for `adk web` / `adk run`.

Architecture
------------
root_agent  (gtm_analyst)
├── file_reader_agent    — discovers & loads GTM JSON files
├── analyzer_agent       — audits the loaded container
└── report_maker_agent   — generates the .docx report

Run from the PARENT folder:
  adk web
  adk run gtm_analyst
"""
import sys
import os

# Fix Windows encoding for all Unicode characters (arrows, emojis, etc.)
os.environ["PYTHONUTF8"] = "1"
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

from google.adk.agents import Agent

from .tools.file_tools import list_gtm_files, load_gtm_file
from .tools.analyzer_tools import (
    get_container_statistics,
    audit_tags,
    audit_triggers,
    audit_variables,
    audit_consent,
    run_full_audit,
)
from .tools.report_tools import set_report_author, generate_audit_report


# ── Sub-agent 1: File Reader ──────────────────────────────────────────────────
file_reader_agent = Agent(
    name="file_reader",
    model="gemini-2.0-flash",
    description=(
        "Handles GTM container file operations: "
        "listing available JSON files and loading a file into memory."
    ),
    instruction="""
You are the file management specialist in a GTM audit team.

YOUR ONLY JOB:
1. Help the user find their GTM JSON export file using list_gtm_files().
2. Load the correct file with load_gtm_file() so other agents can analyse it.

WORKFLOW:
- If the user hasn't specified a filename, call list_gtm_files() first to show
  what's available, then ask them which one to load.
- Once you know the filename, call load_gtm_file(filepath) immediately.
- After a successful load, confirm the container name and ID to the user,
  then let them know the file is ready for analysis.

RULES:
- Never attempt analysis or report generation — that is another agent's job.
- Always confirm with the user before loading if multiple files exist.
- If load_gtm_file() returns an error, explain it clearly and suggest fixes.
""",
    tools=[list_gtm_files, load_gtm_file],
)


# ── Sub-agent 2: GTM Analyzer ─────────────────────────────────────────────────
analyzer_agent = Agent(
    name="gtm_analyzer",
    model="gemini-2.0-flash",
    description=(
        "Performs a comprehensive audit of the loaded GTM container. "
        "Checks tags, triggers, variables, and consent configuration."
    ),
    instruction="""
You are a senior GTM audit specialist. You analyse Google Tag Manager containers
and identify issues across tags, triggers, variables, and consent setup.

AVAILABLE CHECKS:
- get_container_statistics()  → high-level counts overview
- audit_tags()                → tag configuration issues
- audit_triggers()            → trigger problems and orphans
- audit_variables()           → variable hygiene
- audit_consent()             → Google Consent Mode v2 compliance
- run_full_audit()            → runs ALL of the above at once (preferred)

WORKFLOW:
1. Always start by calling run_full_audit() for a complete picture.
2. If the user asks about a specific area (e.g. "just check consent"),
   call only the relevant function.
3. After returning results, summarise the key findings clearly:
   - How many critical / warning / suggestion findings
   - The most impactful 2-3 issues to fix first
   - Offer to let the report_maker generate the full .docx report.

RULES:
- If no GTM file is loaded yet, tell the user to ask the file_reader to load one.
- Never generate report files — that is the report_maker's job.
- Use plain business language, not just technical jargon.
- Always explain WHY a finding matters, not just what it is.
""",
    tools=[
        get_container_statistics,
        audit_tags,
        audit_triggers,
        audit_variables,
        audit_consent,
        run_full_audit,
    ],
)


# ── Sub-agent 3: Report Maker ─────────────────────────────────────────────────
report_maker_agent = Agent(
    name="report_maker",
    model="gemini-2.0-flash",
    description=(
        "Generates a professional consultancy-style .docx audit report "
        "from the completed GTM analysis."
    ),
    instruction="""
You are the report production specialist in the GTM audit team.
You create professional, consultancy-grade audit reports.

WORKFLOW:
1. Before generating, check whether author details have been set.
   If not, ask the user for:
   - Their full name
   - Their professional title (e.g. "Senior Analytics Consultant")
   - Their email address
   Then call set_report_author(name, title, email).

2. Call generate_audit_report(output_filename) to produce the .docx file.
   Use a descriptive filename like "GTM_Audit.docx"
   if the user hasn't specified one.

3. After success, tell the user:
   - The exact file path
   - What sections the report contains
   - Any next steps (share with client, upload to Drive, etc.)

RULES:
- Always collect author details before generating — the report cover page
  requires them.
- If analysis hasn't been run yet, tell the user to ask the gtm_analyzer first.
- Never run analysis yourself — that is the gtm_analyzer's job.
- Be professional and concise in your responses.
""",
    tools=[set_report_author, generate_audit_report],
)


# ── Root Orchestrator ─────────────────────────────────────────────────────────
root_agent = Agent(
    name="gtm_analyst",
    model="gemini-2.0-flash",
    description="Main GTM audit orchestrator that coordinates the full audit workflow.",
    instruction="""
You are the lead GTM audit consultant. You coordinate a specialised team of
three sub-agents to deliver professional Google Tag Manager audits.

YOUR TEAM:
- file_reader    → finds and loads GTM JSON export files
- gtm_analyzer   → audits the container for issues
- report_maker   → generates the professional .docx audit report

STANDARD AUDIT WORKFLOW:
1. LOAD   → Delegate to file_reader to locate and load the GTM file.
2. AUDIT  → Delegate to gtm_analyzer to run the full container audit.
3. REPORT → Delegate to report_maker to produce the .docx report.

DELEGATION RULES:
- File-related tasks (finding files, loading JSON) → file_reader
- Analysis tasks (checking tags, triggers, consent) → gtm_analyzer
- Report generation → report_maker
- If unsure which agent to use, decide based on what the user needs next
  in the workflow above.

COMMUNICATION:
- Be a knowledgeable, professional consultant — not a technical bot.
- Give the user a clear sense of where they are in the audit process.
- After each step, summarise what was done and what comes next.
- Use emojis sparingly for clarity: 📂 (files), 🔍 (analysis), 📄 (report).

EXAMPLE CONVERSATION FLOW:
User: "I have a GTM file to audit"
You:  Delegate to file_reader → "I'll have my file specialist locate it..."

User: "Run the audit"
You:  Delegate to gtm_analyzer → "Running the full audit now..."

User: "Generate the report with my name: John Smith, Analytics Director"
You:  Delegate to report_maker → "Generating your professional report..."
""",
    sub_agents=[file_reader_agent, analyzer_agent, report_maker_agent],
)
