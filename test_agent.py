
import json
import urllib.request
from pathlib import Path
from datetime import datetime

from app.agents.task_understanding import TaskUnderstanding
from app.agents.task_planner import TaskPlanner
from app.agents.tool_registry import ToolRegistry
from app.agents.task_executor import TaskExecutor
from app.security.approval_manager import ApprovalManager
from app.linkedin.content_writer import LinkedInContentWriter


# Initialize JARVIS components

understanding_engine = TaskUnderstanding()
planner = TaskPlanner()
registry = ToolRegistry()
content_writer = LinkedInContentWriter()


# Helper: Call local Qwen model

def ask_qwen(messages):

    data = {
        "model": "qwen2.5:3b",
        "messages": messages,
        "stream": False
    }

    request = urllib.request.Request(
        "http://localhost:11434/api/chat",
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=300) as response:
        result = json.loads(response.read().decode("utf-8"))

    return result["message"]["content"]



# Helper: Find latest valid original draft

def get_latest_draft():

    drafts_folder = Path(__file__).parent / "drafts"

    if not drafts_folder.exists():
        raise FileNotFoundError("Drafts folder does not exist.")

    draft_files = sorted(
        [
            file for file in drafts_folder.glob("linkedin_*.txt")
            if not file.name.startswith("linkedin_improved_")
        ],
        key=lambda file: file.stat().st_mtime,
        reverse=True
    )

    placeholder_phrases = [
        "please provide your latest linkedin draft",
        "please provide your draft",
        "feel free to copy and paste",
        "let me know the context",
        "could you share your draft"
    ]

    for draft_file in draft_files:

        try:
            content = draft_file.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue

        content_lower = content.lower()

        if not content.strip():
            continue

        if any(
            phrase in content_lower
            for phrase in placeholder_phrases
        ):
            continue

        if "POST:" not in content.upper():
            continue

        return draft_file, content

    raise FileNotFoundError(
        "No valid original LinkedIn drafts found."
    )

# Tool 1: Create LinkedIn draft

def create_linkedin_draft(command):

    if not command or not command.strip():
        raise ValueError("A LinkedIn post topic or activity is required.")

    messages = content_writer.build_messages(command)

    content = ask_qwen(messages)

    if not content.strip():
        raise RuntimeError("The AI returned an empty draft.")

    placeholder_phrases = [
        "please provide your latest linkedin draft",
        "please provide your draft",
        "feel free to copy and paste",
        "let me know the context"
    ]

    if any(phrase in content.lower() for phrase in placeholder_phrases):
        raise RuntimeError(
            "JARVIS received a placeholder response instead of a LinkedIn post."
        )

    if "POST:" not in content.upper():
        raise RuntimeError(
            "Generated content does not contain a valid LinkedIn post structure."
        )

    drafts_folder = Path(__file__).parent / "drafts"
    drafts_folder.mkdir(parents=True, exist_ok=True)

    filename = (
        "linkedin_" +
        datetime.now().strftime("%Y%m%d_%H%M%S") +
        ".txt"
    )

    draft_path = drafts_folder / filename
    draft_path.write_text(content, encoding="utf-8")

    if not draft_path.exists():
        raise RuntimeError("Draft file verification failed.")

    return f"Draft successfully saved: {draft_path}"


# Tool 2: Improve LinkedIn draft

def edit_linkedin_draft(command):

    latest_draft, original_content = get_latest_draft()

    messages = content_writer.improve_post(original_content)

    improved_content = ask_qwen(messages)

    if not improved_content.strip():
        raise RuntimeError("Improved draft is empty.")

    if "POST:" not in improved_content.upper():
        raise RuntimeError("Improved content has an invalid format.")

    drafts_folder = latest_draft.parent

    improved_path = drafts_folder / (
        "linkedin_improved_" +
        datetime.now().strftime("%Y%m%d_%H%M%S") +
        ".txt"
    )

    improved_path.write_text(improved_content, encoding="utf-8")

    if not improved_path.exists():
        raise RuntimeError("Improved draft verification failed.")

    return f"Improved draft saved: {improved_path}"


# Tool 3: Review LinkedIn draft

def review_linkedin_draft(command):

    latest_draft, original_content = get_latest_draft()

    messages = content_writer.review_post(original_content)

    review = ask_qwen(messages)

    if not review.strip():
        raise RuntimeError("Review result is empty.")

    return (
        f"Review completed for: {latest_draft.name}\n\n"
        f"{review}"
    )


# Register tools

registry.register(
    "create_linkedin_draft",
    create_linkedin_draft,
    "Generate and save a LinkedIn draft using the local Qwen model."
)

registry.register(
    "edit_linkedin_draft",
    edit_linkedin_draft,
    "Improve and save the latest valid LinkedIn draft."
)

registry.register(
    "review_linkedin_draft",
    review_linkedin_draft,
    "Review the latest valid LinkedIn draft."
)


# Initialize approval and execution

approval_manager = ApprovalManager()

executor = TaskExecutor(
    registry,
    approval_manager
)

# TEST COMMAND

if __name__ == "__main__":

    command = "JARVIS, publish my latest LinkedIn draft."

    print("\nUSER COMMAND:")
    print(command)

    # Understand task

    understanding = understanding_engine.understand(command)

    print("\nTASK UNDERSTANDING:")
    print(understanding)

    # Create plan

    plan = planner.plan(
        understanding,
        user_command=command
    )

    print("\nTASK PLAN:")

    for step in plan:
        print(step)

    # Execute plan

    results = executor.execute(
        plan,
        user_command=command
    )

    print("\nEXECUTION RESULTS:")

    for result in results:
        print(result)
