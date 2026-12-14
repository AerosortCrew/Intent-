"""Callable public app tools for INTENT's Master AI command centre.

Only explicitly implemented, read-only actions are exposed here.
"""
from integrations.master_tools import _search_wikipedia, _search_github


AVAILABLE_COMMAND_TOOLS = [
    {
        "app_id": "wikipedia",
        "app_name": "Wikipedia",
        "actions": ["search"],
        "access": "public_read_only",
        "description": "Search public encyclopedia articles.",
    },
    {
        "app_id": "github",
        "app_name": "GitHub",
        "actions": ["search_repositories"],
        "access": "public_read_only",
        "description": "Search public GitHub repositories.",
    },
]


def execute_app_command(app_id: str, action: str, query: str):
    """Execute one supported app action; never implies private account access."""
    clean_query = query.strip()
    if not clean_query:
        raise ValueError("Please enter a search query.")

    if app_id == "wikipedia" and action == "search":
        return {
            "app_id": app_id,
            "action": action,
            "access": "public_read_only",
            "results": _search_wikipedia(clean_query),
        }

    if app_id == "github" and action == "search_repositories":
        return {
            "app_id": app_id,
            "action": action,
            "access": "public_read_only",
            "results": _search_github(clean_query),
        }

    raise ValueError("That app action is not available yet. Check GET /master/tools.")
