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
    {
        "app_id": "arxiv",
        "app_name": "arXiv",
        "actions": ["search_papers"],
        "access": "public_read_only",
        "description": "Search preprints in physics, mathematics, computer science, statistics, and related research fields.",
    },
    {
        "app_id": "crossref",
        "app_name": "Crossref",
        "actions": ["search_publications"],
        "access": "public_read_only",
        "description": "Search scholarly publication metadata by topic, title, author, or DOI.",
    },
    {
        "app_id": "open-library",
        "app_name": "Open Library",
        "actions": ["search_books"],
        "access": "public_read_only",
        "description": "Search a public book catalogue by title, author, or subject for learning and reading recommendations.",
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



def _search_arxiv(query: str, limit: int = 5):
    """Search arXiv's public Atom API; no API key required."""
    import xml.etree.ElementTree as ET

    params = urllib.parse.urlencode({
        "search_query": f"all:{query}",
        "start": 0,
        "max_results": min(max(limit, 1), 10),
        "sortBy": "relevance",
    })
    url = f"https://export.arxiv.org/api/query?{params}"
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "INTENT-Workspace/1.0", "Accept": "application/atom+xml"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            root = ET.fromstring(response.read())
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"arXiv returned HTTP {error.code}.") from error
    except (urllib.error.URLError, ET.ParseError) as error:
        raise RuntimeError(f"Could not read arXiv results: {error}") from error

    ns = {"atom": "http://www.w3.org/2005/Atom"}
    results = []
    for entry in root.findall("atom:entry", ns):
        authors = [
            node.text for node in entry.findall("atom:author/atom:name", ns)
            if node.text
        ]
        results.append({
            "title": " ".join((entry.findtext("atom:title", default="", namespaces=ns)).split()),
            "authors": authors[:5],
            "published": entry.findtext("atom:published", namespaces=ns),
            "summary": " ".join((entry.findtext("atom:summary", default="", namespaces=ns)).split())[:700],
            "url": entry.findtext("atom:id", namespaces=ns),
        })
    return {"query": query, "results": results}


def _search_crossref(query: str, limit: int = 5):
    """Search Crossref's public works API; no API key required."""
    params = urllib.parse.urlencode({
        "query": query,
        "rows": min(max(limit, 1), 10),
        "select": "DOI,title,author,published-print,published-online,container-title,URL,type",
    })
    url = f"https://api.crossref.org/works?{params}"
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "INTENT-Workspace/1.0 (mailto:contact@intent.local)", "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"Crossref returned HTTP {error.code}.") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Could not reach Crossref: {error.reason}") from error
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise RuntimeError("Crossref returned an invalid response.") from error

    results = []
    for item in (payload.get("message") or {}).get("items", []):
        authors = [
            " ".join(filter(None, [author.get("given"), author.get("family")]))
            for author in item.get("author", [])[:4]
        ]
        date_parts = (
            (item.get("published-print") or item.get("published-online") or {}).get("date-parts") or [[]]
        )[0]
        results.append({
            "title": (item.get("title") or ["Untitled publication"])[0],
            "authors": authors,
            "year": date_parts[0] if date_parts else None,
            "journal": (item.get("container-title") or [None])[0],
            "doi": item.get("DOI"),
            "type": item.get("type"),
            "url": item.get("URL"),
        })
    return {
        "query": query,
        "total_found": (payload.get("message") or {}).get("total-results", len(results)),
        "results": results,
    }



def _search_open_library(query: str, limit: int = 5):
    """Search Open Library's public books API; no API key required."""
    params = urllib.parse.urlencode({
        "q": query,
        "limit": min(max(limit, 1), 10),
        "fields": "key,title,author_name,first_publish_year,edition_count,subject",
    })
    url = f"https://openlibrary.org/search.json?{params}"
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "INTENT-Workspace/1.0 (educational search)", "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"Open Library returned HTTP {error.code}.") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Could not reach Open Library: {error.reason}") from error
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise RuntimeError("Open Library returned an invalid response.") from error

    results = []
    for item in payload.get("docs", [])[:limit]:
        key = item.get("key")
        results.append({
            "title": item.get("title"),
            "authors": (item.get("author_name") or [])[:4],
            "first_publish_year": item.get("first_publish_year"),
            "edition_count": item.get("edition_count"),
            "subjects": (item.get("subject") or [])[:5],
            "url": f"https://openlibrary.org{key}" if key else None,
        })
    return {"query": query, "total_found": payload.get("numFound", len(results)), "results": results}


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

    if app_id == "arxiv" and action == "search_papers":
        return {
            "app_id": app_id,
            "action": action,
            "access": "public_read_only",
            **_search_arxiv(clean_query),
        }

    if app_id == "crossref" and action == "search_publications":
        return {
            "app_id": app_id,
            "action": action,
            "access": "public_read_only",
            **_search_crossref(clean_query),
        }

    if app_id == "open-library" and action == "search_books":
        return {
            "app_id": app_id,
            "action": action,
            "access": "public_read_only",
            **_search_open_library(clean_query),
        }

    raise ValueError("That app action is not available yet. Check GET /master/tools.")
