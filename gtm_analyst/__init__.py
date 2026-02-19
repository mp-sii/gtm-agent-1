"""
GTM Analyst — ADK Agent Package
================================
This __init__.py makes the agent discoverable by the ADK CLI.

ADK looks for `root_agent` exported from this package.
The import below ensures `agent.py` is loaded and `root_agent`
is accessible as `gtm_analyst.agent.root_agent`.

Run from the PARENT directory (gtm_audit_project/):
    adk web
    adk run gtm_analyst
"""

from . import agent
