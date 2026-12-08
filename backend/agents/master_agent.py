import json
import os
import urllib.error
import urllib.request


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
                "content": "You are INTENT's Master Agent. Return valid JSON only.",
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


def understand_goal(goal: str):
    goal = goal.strip()

    if not goal:
        return {"error": "Please enter a goal."}

    prompt = f"""
You are the Master AI Agent of INTENT, an adaptive workspace.

Understand the user's goal and design a useful workspace.

User goal: {goal}

Return ONLY valid JSON with this structure:
{{
    "project_type": "short project category",
    "summary": "what the user wants to achieve",
    "sections": [
        {{
            "name": "section name",
            "purpose": "what the section is for"
        }}
    ],
    "recommended_tools": ["tool names"],
    "first_steps": ["step 1", "step 2", "step 3"]
}}

Choose only sections and tools relevant to the user's goal.
"""

    errors = []

    for provider in PROVIDERS:
        try:
            return call_provider(provider, prompt)
        except Exception as error:
            errors.append(f"{provider['name']}: {str(error)}")

    return {"error": "All AI providers failed. " + " | ".join(errors)}
