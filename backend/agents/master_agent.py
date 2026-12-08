import json
import os
import urllib.error
import urllib.request

from integrations.app_catalog import APP_CATALOG


PROVIDERS = [
    {
        "name": "OpenRouter",
        "url": "https://openrouter.ai/api/v1/chat/completions",
        "key": "OPENROUTER_API_KEY",
        "model": "OPENROUTER_MODEL",
        "default_model": "openai/gpt-oss-120b",
    },
    {
        "name": "Groq",
        "url": "https://api.groq.com/openai/v1/chat/completions",
        "key": "GROQ_API_KEY",
        "model": "GROQ_MODEL",
        "default_model": "openai/gpt-oss-120b",
    },
]


def call_provider(provider, prompt):
    api_key = os.getenv(provider["key"])
    model = os.getenv(provider["model"], provider["default_model"])

    if not api_key:
        raise RuntimeError(provider["key"] + " is missing.")

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are INTENT's Master Agent. Return valid JSON only. "
                    "Never invent application IDs or claim an integration is connected."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
    }

    request = urllib.request.Request(
        provider["url"],
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {error.code}: {details}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Network error: {error.reason}") from error
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise RuntimeError("The provider returned an invalid response.") from error

    try:
        answer = result["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, AttributeError) as error:
        raise RuntimeError("The provider response did not contain a valid answer.") from error

    if answer.startswith("```"):
        answer = answer.split("\n", 1)[-1]
        answer = answer.rsplit("```", 1)[0].strip()

    try:
        parsed = json.loads(answer)
    except json.JSONDecodeError as error:
        raise RuntimeError("The Master Agent returned invalid JSON.") from error

    if not isinstance(parsed, dict):
        raise RuntimeError("The Master Agent response must be a JSON object.")

    return parsed


def validate_workspace(result):
    """Keep the generated plan tied to real catalogue entries."""
    valid_apps = {app["id"]: app for app in APP_CATALOG}

    groups = result.get("workflow_groups", [])
    if not isinstance(groups, list):
        groups = []

    validated_groups = []
    for group in groups:
        if not isinstance(group, dict):
            continue

        raw_ids = group.get("app_ids", [])
        if not isinstance(raw_ids, list):
            raw_ids = []

        app_ids = []
        for app_id in raw_ids:
            if isinstance(app_id, str) and app_id in valid_apps and app_id not in app_ids:
                app_ids.append(app_id)

        if not app_ids:
            continue

        validated_groups.append({
            "name": str(group.get("name", "Workflow group"))[:80],
            "purpose": str(group.get("purpose", ""))[:500],
            "sequence": app_ids,
            "app_ids": app_ids,
            "handoff": str(group.get("handoff", ""))[:500],
        })

    result["workflow_groups"] = validated_groups

    layout = result.get("layout", {})
    if not isinstance(layout, dict):
        layout = {}

    allowed_modes = {"focus", "split", "grid", "project"}
    mode = layout.get("mode", "project")
    if not isinstance(mode, str) or mode not in allowed_modes:
        mode = "project"

    panels = layout.get("panels", [])
    if not isinstance(panels, list):
        panels = []

    validated_panels = []
    for panel in panels:
        if not isinstance(panel, dict):
            continue
        app_id = panel.get("app_id")
        if not isinstance(app_id, str) or app_id not in valid_apps:
            continue
        size = panel.get("size", "medium")
        if not isinstance(size, str) or size not in {"small", "medium", "large"}:
            size = "medium"
        validated_panels.append({
            "app_id": app_id,
            "role": str(panel.get("role", ""))[:160],
            "size": size,
        })

    result["layout"] = {
        "mode": mode,
        "panels": validated_panels,
    }

    return result


def understand_goal(goal: str):
    goal = goal.strip()

    if not goal:
        return {"error": "Please enter a goal."}

    catalogue = [
        {
            "id": app["id"],
            "name": app["name"],
            "category": app["category"],
        }
        for app in APP_CATALOG
    ]

    prompt = f"""
You are the Master AI Agent of INTENT.

INTENT is an AI-powered adaptive workspace that transforms a user's goal
into a complete, personalised working environment.

USER GOAL:
{goal}

AVAILABLE APPLICATION CATALOGUE:
{json.dumps(catalogue, ensure_ascii=False)}

Design a practical workspace for this goal. Select applications from DIFFERENT
categories when that improves the result. Applications must have distinct,
useful responsibilities. Do not select tools just because they are available.
Do not invent app IDs. Do not assume an API is connected: recommend apps and
describe handoffs, but do not claim actions have already been performed.

Return ONLY valid JSON in exactly this general structure:
{{
  "project_type": "short project category",
  "summary": "what the user wants to achieve",
  "sections": [
    {{
      "name": "workspace section",
      "purpose": "what the user does here"
    }}
  ],
  "workflow_groups": [
    {{
      "name": "meaningful duo, trio or multi-app group",
      "purpose": "the shared outcome of this group",
      "app_ids": ["valid-catalogue-id-1", "valid-catalogue-id-2"],
      "handoff": "what information passes between the applications"
    }}
  ],
  "layout": {{
    "mode": "focus, split, grid or project",
    "panels": [
      {{
        "app_id": "valid-catalogue-id",
        "role": "why this panel is needed",
        "size": "small, medium or large"
      }}
    ]
  }},
  "recommended_tools": ["application names from the catalogue"],
  "first_steps": ["clear first action", "next action", "next action"]
}}

Make the workspace adaptable: choose a layout that suits the goal, not a fixed
layout for every user. Keep the number of applications and sections relevant.
If a task needs only two applications, do not force a trio or larger group.
"""

    errors = []

    for provider in PROVIDERS:
        try:
            return validate_workspace(call_provider(provider, prompt))
        except Exception as error:
            errors.append(f"{provider['name']}: {str(error)}")

    return {"error": "All AI providers failed. " + " | ".join(errors)}
