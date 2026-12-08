def generate_workspace(goal: str):
    goal = goal.strip()

    if not goal:
        return {"error": "Please enter a goal."}

    sections = {
        "research": "Explore information and useful sources.",
        "ideas": "Develop and organise ideas.",
        "learning": "Understand concepts and learn new skills.",
        "programming": "Build and test your project.",
        "documentation": "Record progress and decisions.",
        "presentation": "Prepare your final presentation."
    }

    return {
        "project": "INTENT",
        "goal": goal,
        "workspace": {
            key: {
                "title": key.replace("_", " ").title(),
                "description": description
            }
            for key, description in sections.items()
        }
    }
