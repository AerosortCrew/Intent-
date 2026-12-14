"""Public, read-only tools used by INTENT's Master Agent."""
import json
import re
import urllib.parse
import urllib.request


def _get_json(url, headers=None):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "INTENT-Workspace/1.0", **(headers or {})},
    )
    with urllib.request.urlopen(request, timeout=8) as response:
        return json.loads(response.read().decode("utf-8"))


def _search_wikipedia(query):
    params = urllib.parse.urlencode({
        "action": "query", "list": "search", "srsearch": query,
        "format": "json", "utf8": 1, "srlimit": 5,
    })
    data = _get_json("https://en.wikipedia.org/w/api.php?" + params)
    return [
        {
            "title": item.get("title", ""),
            "snippet": re.sub(r"<[^>]+>", "", item.get("snippet", "")),
            "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(
                item.get("title", "").replace(" ", "_")
            ),
        }
        for item in data.get("query", {}).get("search", [])
    ]


def _search_github(query):
    params = urllib.parse.urlencode({
        "q": query, "sort": "stars", "order": "desc", "per_page": 5
    })
    data = _get_json(
        "https://api.github.com/search/repositories?" + params,
        {"Accept": "application/vnd.github+json"},
    )
    return [
        {
            "name": item.get("full_name"),
            "description": item.get("description"),
            "url": item.get("html_url"),
            "stars": item.get("stargazers_count", 0),
        }
        for item in data.get("items", [])
    ]


def get_master_agent_context(goal):
    """Fetch relevant public app data; never accesses private user accounts."""
    text = goal.lower()
    context = {
        "tools_used": [],
        "wikipedia": [],
        "github_public_repositories": [],
        "notes": [],
    }
    research_terms = ("research", "science", "learn", "study", "history", "explain", "project", "idea")
    code_terms = ("code", "coding", "program", "software", "website", "app", "prototype", "github", "develop")
    query = " ".join(re.findall(r"[a-zA-Z0-9+#.-]+", goal))[:140].strip()

    if any(term in text for term in research_terms):
        try:
            context["wikipedia"] = _search_wikipedia(query)
            context["tools_used"].append("Wikipedia public search API")
        except Exception as error:
            context["notes"].append("Wikipedia search unavailable: " + str(error)[:180])

    if any(term in text for term in code_terms):
        try:
            context["github_public_repositories"] = _search_github(query)
            context["tools_used"].append("GitHub public repository search API")
        except Exception as error:
            context["notes"].append("GitHub repository search unavailable: " + str(error)[:180])

    return context
