"""Callable public and user-authorised app tools for INTENT's Master AI command centre."""
import json
import urllib.error
import urllib.parse
import urllib.request

from integrations.master_tools import _search_wikipedia, _search_github
from integrations.app_catalog import APP_CATALOG
from integrations.google_workspace import list_drive_files, create_google_doc, create_google_presentation, create_google_spreadsheet


AVAILABLE_COMMAND_TOOLS = [
    {
        "app_id": "intent-native",
        "app_name": "INTENT Master Agent",
        "actions": [
            "chat_response",
            "generate_code",
            "create_design_brief",
            "analyze_data",
            "draft_document",
            "create_learning_material",
            "draft_message",
            "create_presentation_content",
        ],
        "access": "intent_native",
        "description": "Create code, design briefs, data analysis, document drafts, learning materials, communication drafts, and presentation outlines directly in INTENT chat. These outputs are generated in INTENT and are not automatically written into external apps.",
    },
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
        "actions": ["search_repositories", "get_repository", "read_readme"],
        "access": "public_read_only",
        "description": "Search public GitHub repositories; get public repository details using owner/repository; or read a public repository README using owner/repository. No private account access.",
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
    {"app_id":"stack-exchange","app_name":"Stack Exchange","actions":["search_questions"],"access":"public_read_only","description":"Search public Stack Overflow programming and technical questions."},
    {"app_id":"hacker-news","app_name":"Hacker News","actions":["search_stories"],"access":"public_read_only","description":"Search public technology, startup, and programming stories."},
    {"app_id":"internet-archive","app_name":"Internet Archive","actions":["search_archive"],"access":"public_read_only","description":"Search the public archive catalogue for books, texts, audio, video, and media."},
    {"app_id":"wikimedia-commons","app_name":"Wikimedia Commons","actions":["search_media"],"access":"public_read_only","description":"Search openly licensed and public-domain media files."},
    {"app_id":"world-bank","app_name":"World Bank Data","actions":["search_indicators"],"access":"public_read_only","description":"Find public development indicators for data analysis."},
    {
        "app_id": "open-library",
        "app_name": "Open Library",
        "actions": ["search_books"],
        "access": "public_read_only",
        "description": "Search a public book catalogue by title, author, or subject for learning and reading recommendations.",
    },
    {
        "app_id": "google-drive",
        "app_name": "Google Drive",
        "actions": ["list_files"],
        "access": "user_oauth",
        "description": "Search the signed-in user Google Drive files that INTENT is authorised to access. Requires Google connection.",
    },
    {
        "app_id": "google-docs",
        "app_name": "Google Docs",
        "actions": ["create_document"],
        "access": "user_oauth",
        "description": "Create a Google Doc. Supply title, then newline, ---, then document content. Requires Google connection.",
    },
    {
        "app_id": "google-slides",
        "app_name": "Google Slides",
        "actions": ["create_presentation"],
        "access": "user_oauth",
        "description": "Create a blank Google Slides presentation. Supply the presentation title. Requires Google connection.",
    },
    {
        "app_id": "google-sheets",
        "app_name": "Google Sheets",
        "actions": ["create_spreadsheet"],
        "access": "user_oauth",
        "description": "Create a Google spreadsheet. Supply a title, optionally followed by newline, ---, then JSON rows such as [[\"Name\",\"Score\"],[\"A\",10]]. Requires Google connection.",
    },
    {
        "app_id": "youtube",
        "app_name": "YouTube",
        "actions": ["search_videos"],
        "access": "api_key",
        "description": "Search public YouTube videos by topic. Requires the free-quota YouTube Data API key in YOUTUBE_API_KEY.",
    },
]

# Apps without an implemented API action remain available as honest launch handoffs.
_EXISTING_TOOL_IDS = {tool["app_id"] for tool in AVAILABLE_COMMAND_TOOLS}
_LAUNCHABLE_APPS = {
    app["id"]: app for app in APP_CATALOG if app["id"] not in _EXISTING_TOOL_IDS
}
for _app in _LAUNCHABLE_APPS.values():
    AVAILABLE_COMMAND_TOOLS.append({
        "app_id": _app["id"],
        "app_name": _app["name"],
        "actions": ["launch_app"],
        "access": "launch_only",
        "description": (
            f"Open {_app['name']} in a new browser tab. This is a launch handoff only; "
            "INTENT does not read, create, or modify data in this app through an API."
        ),
    })



def _github_public_get(path: str):
    """Read public GitHub repository metadata without account credentials."""
    request = urllib.request.Request(
        "https://api.github.com" + path,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "INTENT-Workspace/1.0",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise ValueError("That public GitHub repository or README was not found.") from error
        raise RuntimeError(f"GitHub returned HTTP {error.code}; public API rate limits may apply.") from error
    except (urllib.error.URLError, json.JSONDecodeError, UnicodeDecodeError) as error:
        raise RuntimeError(f"Could not read GitHub public data: {error}") from error


def _github_repo_path(query: str) -> str:
    parts = query.strip().strip("/").split("/")
    if len(parts) < 2 or not all(parts[:2]):
        raise ValueError("Please provide a public repository as owner/repository.")
    owner, name = parts[0], parts[1]
    if any(char in owner + name for char in " ?#"):
        raise ValueError("Repository must be supplied as owner/repository.")
    return f"/repos/{urllib.parse.quote(owner, safe='')}/{urllib.parse.quote(name, safe='')}"


def _search_youtube_videos(query: str, limit: int = 5):
    """Search public YouTube videos through the official Data API."""
    api_key = __import__("os").getenv("YOUTUBE_API_KEY")
    if not api_key:
        raise ValueError("Add YOUTUBE_API_KEY to Codespaces secrets to enable YouTube search.")
    params = urllib.parse.urlencode({
        "part": "snippet",
        "q": query,
        "type": "video",
        "maxResults": min(max(limit, 1), 10),
        "key": api_key,
    })
    payload = _get_json(
        "https://www.googleapis.com/youtube/v3/search?" + params,
        "YouTube",
    )
    return {
        "query": query,
        "results": [
            {
                "title": (item.get("snippet") or {}).get("title"),
                "channel": (item.get("snippet") or {}).get("channelTitle"),
                "published_at": (item.get("snippet") or {}).get("publishedAt"),
                "description": (item.get("snippet") or {}).get("description"),
                "url": "https://www.youtube.com/watch?v=" + item["id"]["videoId"],
            }
            for item in payload.get("items", [])
            if (item.get("id") or {}).get("videoId")
        ],
    }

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



def _get_json(url, label):
    request = urllib.request.Request(url, headers={"User-Agent": "INTENT-Workspace/1.0", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError) as error:
        raise RuntimeError(f"{label} search failed: {error}") from error
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise RuntimeError(f"{label} returned an invalid response.") from error


def _search_stack_exchange(query: str, limit: int = 5):
    params = urllib.parse.urlencode({"site":"stackoverflow","q":query,"pagesize":min(max(limit,1),10),"order":"desc","sort":"relevance"})
    payload = _get_json(f"https://api.stackexchange.com/2.3/search/advanced?{params}", "Stack Exchange")
    return {"query":query,"results":[{"title":x.get("title"),"score":x.get("score"),"answer_count":x.get("answer_count"),"is_answered":x.get("is_answered"),"tags":x.get("tags",[])[:6],"url":x.get("link")} for x in payload.get("items",[])[:limit]]}


def _search_hacker_news(query: str, limit: int = 5):
    params = urllib.parse.urlencode({"query":query,"tags":"story","hitsPerPage":min(max(limit,1),10)})
    payload = _get_json(f"https://hn.algolia.com/api/v1/search?{params}", "Hacker News")
    return {"query":query,"results":[{"title":x.get("title"),"points":x.get("points"),"comments":x.get("num_comments"),"author":x.get("author"),"url":x.get("url") or (f"https://news.ycombinator.com/item?id={x.get('objectID')}" if x.get("objectID") else None)} for x in payload.get("hits",[])[:limit]]}


def _search_internet_archive(query: str, limit: int = 5):
    params = urllib.parse.urlencode([("q",query),("fl[]","identifier"),("fl[]","title"),("fl[]","creator"),("fl[]","year"),("fl[]","mediatype"),("rows",min(max(limit,1),10)),("output","json")])
    payload = _get_json(f"https://archive.org/advancedsearch.php?{params}", "Internet Archive")
    response = payload.get("response") or {}
    return {"query":query,"total_found":response.get("numFound",0),"results":[{"title":x.get("title"),"creator":x.get("creator"),"year":x.get("year"),"media_type":x.get("mediatype"),"url":f"https://archive.org/details/{x.get('identifier')}"} for x in response.get("docs",[])[:limit]],"note":"Check item access and rights on its page; catalogue inclusion does not guarantee free reuse."}


def _search_wikimedia_commons(query: str, limit: int = 5):
    params = urllib.parse.urlencode({"action":"query","generator":"search","gsrsearch":query,"gsrnamespace":6,"gsrlimit":min(max(limit,1),10),"prop":"imageinfo","iiprop":"url","iiurlwidth":640,"format":"json"})
    payload = _get_json(f"https://commons.wikimedia.org/w/api.php?{params}", "Wikimedia Commons")
    pages=(payload.get("query") or {}).get("pages",{})
    return {"query":query,"results":[{"title":x.get("title"),"file_page":f"https://commons.wikimedia.org/?curid={x.get('pageid')}","image_url":((x.get("imageinfo") or [{}])[0]).get("thumburl") or ((x.get("imageinfo") or [{}])[0]).get("url"),"note":"Check the file page for licence and attribution requirements."} for x in pages.values()]}


def _search_world_bank_indicators(query: str, limit: int = 5):
    params=urllib.parse.urlencode({"format":"json","per_page":1000,"source":2})
    payload=_get_json(f"https://api.worldbank.org/v2/indicator?{params}","World Bank")
    indicators=payload[1] if isinstance(payload,list) and len(payload)>1 and isinstance(payload[1],list) else []
    terms=[x.lower() for x in query.split() if len(x)>2]
    matches=[]
    for x in indicators:
        name=x.get("name") or ""
        if terms and all(term in name.lower() for term in terms):
            code=x.get("id")
            matches.append({"indicator":name,"indicator_code":code,"url":f"https://data.worldbank.org/indicator/{code}" if code else None})
            if len(matches)>=min(max(limit,1),10): break
    return {"query":query,"results":matches,"note":"This finds indicator definitions only; downloading values and charting are not implemented yet."}


def execute_app_command(app_id: str, action: str, query: str, google_access_token: str = None, workspace_goal: str = "", conversation_context: str = ""):
    """Execute one supported app action; never implies private account access."""
    clean_query = query.strip()
    if not clean_query:
        raise ValueError("Please enter a search query.")

    if app_id == "intent-native":
        from agents.master_agent import generate_native_output
        return generate_native_output(
            task=action,
            user_request=clean_query,
            workspace_goal=workspace_goal,
            conversation_context=conversation_context
        )

    if action == "launch_app" and app_id in _LAUNCHABLE_APPS:
        app = _LAUNCHABLE_APPS[app_id]
        return {
            "app_id": app_id,
            "app_name": app["name"],
            "action": "launch_app",
            "access": "launch_only",
            "url": app["url"],
            "message": "This opens the application. Data transfer and account actions are not connected.",
        }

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

    if app_id == "youtube" and action == "search_videos":
        return {
            "app_id": app_id,
            "action": action,
            "access": "api_key",
            **_search_youtube_videos(clean_query),
        }

    if app_id == "github" and action == "get_repository":
        repo_data = _github_public_get(_github_repo_path(clean_query))
        return {
            "app_id": app_id, "action": action, "access": "public_read_only",
            "name": repo_data.get("full_name"),
            "description": repo_data.get("description"),
            "stars": repo_data.get("stargazers_count"),
            "language": repo_data.get("language"),
            "license": (repo_data.get("license") or {}).get("spdx_id"),
            "default_branch": repo_data.get("default_branch"),
            "url": repo_data.get("html_url"),
        }

    if app_id == "github" and action == "read_readme":
        repo_path = _github_repo_path(clean_query)
        readme = _github_public_get(repo_path + "/readme")
        try:
            content = __import__("base64").b64decode(readme.get("content", "")).decode("utf-8", errors="replace")
        except Exception as error:
            raise RuntimeError("GitHub README could not be decoded.") from error
        return {
            "app_id": app_id, "action": action, "access": "public_read_only",
            "repository": clean_query.strip(),
            "content": content[:12000],
            "url": readme.get("html_url"),
            "note": "Only the first 12,000 characters are returned.",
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


    if app_id == "stack-exchange" and action == "search_questions":
        return {"app_id":app_id,"action":action,"access":"public_read_only",**_search_stack_exchange(clean_query)}
    if app_id == "hacker-news" and action == "search_stories":
        return {"app_id":app_id,"action":action,"access":"public_read_only",**_search_hacker_news(clean_query)}
    if app_id == "internet-archive" and action == "search_archive":
        return {"app_id":app_id,"action":action,"access":"public_read_only",**_search_internet_archive(clean_query)}
    if app_id == "wikimedia-commons" and action == "search_media":
        return {"app_id":app_id,"action":action,"access":"public_read_only",**_search_wikimedia_commons(clean_query)}
    if app_id == "world-bank" and action == "search_indicators":
        return {"app_id":app_id,"action":action,"access":"public_read_only",**_search_world_bank_indicators(clean_query)}


    if app_id == "google-drive" and action == "list_files":
        if not google_access_token:
            raise ValueError("Connect Google Workspace in INTENT before using Google Drive.")
        return {"app_id": app_id, "action": action, "access": "user_oauth",
                **list_drive_files(google_access_token, clean_query)}

    if app_id == "google-docs" and action == "create_document":
        if not google_access_token:
            raise ValueError("Connect Google Workspace in INTENT before using Google Docs.")
        parts = clean_query.split("\n---\n", 1)
        title = parts[0].strip()[:200] or "Created with INTENT"
        content = parts[1].strip() if len(parts) > 1 else ""
        return {"app_id": app_id, "action": action, "access": "user_oauth",
                **create_google_doc(google_access_token, title, content)}

    if app_id == "google-slides" and action == "create_presentation":
        if not google_access_token:
            raise ValueError("Connect Google Workspace in INTENT before using Google Slides.")
        return {"app_id": app_id, "action": action, "access": "user_oauth",
                **create_google_presentation(google_access_token, clean_query[:200])}

    if app_id == "google-sheets" and action == "create_spreadsheet":
        if not google_access_token:
            raise ValueError("Connect Google Workspace in INTENT before using Google Sheets.")
        parts = clean_query.split("\\n---\\n", 1)
        title = parts[0].strip()[:200] or "Created with INTENT"
        rows = None
        if len(parts) > 1 and parts[1].strip():
            try:
                rows = json.loads(parts[1].strip())
            except json.JSONDecodeError as error:
                raise ValueError("Spreadsheet data after --- must be valid JSON row arrays.") from error
        return {"app_id": app_id, "action": action, "access": "user_oauth",
                **create_google_spreadsheet(google_access_token, title, rows)}

    raise ValueError("That app action is not available yet. Check GET /master/tools.")
