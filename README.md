# GTM Analyst — ADK Audit Agent

AI-powered Google Tag Manager audit system built with Google ADK.
Upload a GTM JSON export and get a professional consultancy-style report.

---

## Folder Structure

```
gtm_audit_project/          ← run ALL adk commands from here
│
├── requirements.txt
│
└── gtm_analyst/            ← agent package (don't run adk from inside here)
    ├── __init__.py         ← makes the package discoverable by ADK
    ├── agent.py            ← defines root_agent + 3 sub-agents
    ├── shared_state.py     ← in-memory store shared across sub-agents
    ├── .env                ← your API key (copy from .env.example)
    ├── .env.example        ← template
    │
    └── tools/
        ├── __init__.py
        ├── file_tools.py       ← list_gtm_files, load_gtm_file
        ├── analyzer_tools.py   ← audit_tags, audit_triggers, run_full_audit …
        └── report_tools.py     ← set_report_author, generate_audit_report
```

---

## Agent Architecture

```
root_agent (gtm_analyst)
│  Orchestrates the full audit workflow
│
├── file_reader
│     Tools: list_gtm_files · load_gtm_file
│     Job: find and load the GTM JSON export
│
├── gtm_analyzer
│     Tools: get_container_statistics · audit_tags · audit_triggers
│            audit_variables · audit_consent · run_full_audit
│     Job: validate the container against the GTM audit checklist
│
└── report_maker
      Tools: set_report_author · generate_audit_report
      Job: produce the professional .docx report
```

---

## Setup

### 1. Install dependencies
```bash
# From gtm_audit_project/
pip install -r requirements.txt
```

### 2. Configure your API key
```bash
# From inside gtm_analyst/
cp .env.example .env
# Edit .env and replace 'your-api-key-here' with your real key
# Get a key at: https://aistudio.google.com/app/apikey
```

### 3. (Optional) Install Node.js for report generation
The report_maker generates `.docx` files using Node.js + the `docx` library.
- Download Node.js: https://nodejs.org  
- After installing: `npm install -g docx`

---

## Running

Always run `adk` commands from **`gtm_audit_project/`** (the parent folder):

```bash
# Web interface (recommended — browser chat UI)
adk web

# Command-line interface
adk run gtm_analyst

# Run a single turn
adk run gtm_analyst --message "List the GTM files in ./samples"
```

Then open http://localhost:8000 for the web UI.

---

## Typical Audit Conversation

```
You:   I have a GTM export at ./samples/my-container.json

Agent: I'll ask file_reader to load it...
       ✅ Loaded: My Container (GTM-ABC123) — 87 tags, 64 triggers, 42 variables

You:   Run the full audit

Agent: Running the full audit via gtm_analyzer...
       🔴 Critical (3): UA legacy tags, duplicate GA4 config, missing consent
       ⚠️  Warnings (8): orphan triggers, broad click triggers ...
       💡 Suggestions (12): naming conventions, unused variables ...

You:   Generate the report. My name is Jane Smith, Analytics Director.

Agent: Asking report_maker to collect author details and generate the report...
       ✅ Report saved: GTM_Audit_GTM-ABC123_2026-02-17.docx
```

---

## Customisation

### Add a new analysis rule
Open `gtm_analyst/tools/analyzer_tools.py` and add a method.
The `gtm_analyzer` sub-agent will automatically be able to call it
once you add it to the `tools=` list in `agent.py`.

### Change report branding
Open `gtm_analyst/tools/report_tools.py` and edit the colour constants
at the top of `_build_node_script()`.

### Change agent behaviour
Edit the `instruction=` strings in `agent.py`. Each sub-agent has its own
instruction block — change tone, add rules, or restrict scope there.
