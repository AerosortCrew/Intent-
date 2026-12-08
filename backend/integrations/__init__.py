cat > agents/workspace_generator.py <<'PY'
def generate_workspace(goal: str):
    goal = goal.strip()

    if not goal:
        return {"error": "Please enter a goal."}

    return {
        "project": "INTENT",
        "goal": goal,
        "workspace": {
            "research": {
                "title": "Research",
                "description": "Explore information and useful sources."
            },
            "ideas": {
                "title": "Idea Generation",
                "description": "Develop and organise ideas."
            },
            "learning": {
                "title": "Learning",
                "description": "Understand concepts and learn new skills."
            },
            "programming": {
                "title": "Programming",
                "description": "Build and test your project."
            },
            "documentation": {
                "title": "Documentation",
                "description": "Record progress and decisions."
            },
            "presentation": {
                "title": "Presentation",
                "description": "Prepare your final presentation."
            }
        }
    }
PY