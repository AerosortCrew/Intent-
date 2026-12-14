"""Callable public app tools for INTENT's Master AI command centre.

Only explicitly implemented, read-only actions are exposed here.
"""
import json
import urllib.error
import urllib.parse
import urllib.request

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
    {
        "app_id": "openalex",
        "app_name": "OpenAlex",
        "actions": ["search_works"],
        "access": "public_read_only",
        "description": "Search academic papers, research articles, books, and scholarly works. Use for academic or scientific research.",
    },
]


def _search_openalex(query: str, limit: int = 5):
    """Search OpenAlex scholarly works using its public REST API."""
    params = urllib.parse.urlencode({
        "search": query,
        "per-page": min(max(limit, 1), 10),
    })
    url = f"https://api.openalex.org/works?{params}"
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "INTENT-Workspace/1.0 (academic research search)",
            "Accept": "application/json",
        },
        method="GET",
    )

    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"OpenAlex returned HTTP {error.code}: {details[:180]}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Could not reach OpenAlex: {error.reason}") from error
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise RuntimeError("OpenAlex returned an invalid response.") from error

    results = []
    for item in payload.get("results", [])[:limit]:
        location = item.get("primary_location") or {}
        source = location.get("source") or {}
        open_access = item.get("open_access") or {}
        authorships = item.get("authorships") or []
        authors = [
            (entry.get("author") or {}).get("display_name")
            for entry in authorships[:4]
            if (entry.get("author") or {}).get("display_name")
        ]
        results.append({
            "title": item.get("title") or "Untitled scholarly work",
            "year": item.get("publication_year"),
            "authors": authors,
            "journal_or_source": source.get("display_name"),
            "cited_by_count": item.get("cited_by_count", 0),
            "doi": item.get("doi"),
            "open_access": bool(open_access.get("is_oa")),
            "url": location.get("landing_page_url") or item.get("doi") or item.get("id"),
        })

    return {
        "query": query,
        "total_found": (payload.get("meta") or {}).get("count", len(results)),
        "results": results,
        "note": "OpenAlex is an academic works index. Open-access status does not guarantee that every linked full text is freely available.",
    }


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

    if app_id == "openalex" and action == "search_works":
        return {
            "app_id": app_id,
            "action": action,
            "access": "public_read_only",
            **_search_openalex(clean_query),
        }

    raise ValueError("That app action is not available yet. Check GET /master/tools.")
