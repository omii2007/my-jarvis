
import json
import urllib.request
import urllib.error


class TaskUnderstanding:

    def __init__(self, model="qwen2.5:3b"):
        self.model = model
        self.api_url = "http://localhost:11434/api/chat"

    def understand(self, command):

        if not command or not command.strip():
            return {
                "goal": "",
                "intent": "unknown",
                "platform": "none",
                "actions": [],
                "requires_approval": False,
                "error": "Command cannot be empty."
            }

        system_prompt = """
You are the task understanding engine of JARVIS.

Return ONLY valid JSON using this structure:

{
    "goal": "What the user wants",
    "intent": "chat or task",
    "platform": "linkedin, youtube, computer, or none",
    "actions": [],
    "requires_approval": false
}

RULES:
1. Identify the user's actual goal.
2. Break the goal into simple actions.
3. Never assume the topic is AI.
4. Never invent personal experiences or facts.
5. Creating and editing drafts do not require approval.
6. Publishing, sending messages and deleting files require approval.
7. Never add publishing unless explicitly requested.
8. Creating a LinkedIn post means creating a draft.
9. Ordinary conversation must be classified as chat.
10. Return valid JSON only.
"""

        data = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": command
                }
            ],
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0,
                "num_ctx": 4096,
                "num_predict": 512
            }
        }

        request = urllib.request.Request(
            self.api_url,
            data=json.dumps(data).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        try:
            with urllib.request.urlopen(
                request, timeout=180
            ) as response:

                result = json.loads(
                    response.read().decode("utf-8")
                )

            ai_response = result["message"]["content"]

            try:
                understanding = json.loads(ai_response)
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Model returned invalid JSON: {error}"
                )

            required_fields = [
                "goal",
                "intent",
                "platform",
                "actions",
                "requires_approval"
            ]

            for field in required_fields:
                if field not in understanding:
                    raise ValueError(
                        f"Missing required field: {field}"
                    )

            if not isinstance(understanding["actions"], list):
                raise ValueError("Actions must be a list")

            command_lower = command.lower()

            negative_publishing_phrases = [
                "don't publish", "do not publish",
                "dont publish", "never publish",
                "don't post", "do not post",
                "dont post", "never post",
                "don't upload", "do not upload",
                "dont upload"
            ]

            negative_publishing = any(
                phrase in command_lower
                for phrase in negative_publishing_phrases
            )

            publishing_requested = (
                not negative_publishing
                and any(
                    phrase in command_lower
                    for phrase in [
                        "publish",
                        "post it",
                        "share it publicly",
                        "upload it"
                    ]
                )
            )

            if not publishing_requested:
                understanding["actions"] = [
                    action
                    for action in understanding["actions"]
                    if not any(
                        word in action.lower()
                        for word in [
                            "publish",
                            "upload",
                            "post on linkedin",
                            "post to linkedin",
                            "share publicly"
                        ]
                    )
                ]

            # Detect application launch commands.

            application_names = [
                "notepad",
                "calculator",
                "chrome",
                "vscode",
                "code editor",
                "vs code",
                "visual studio code",
                "spotify",
                "clock",
                "paint",
                "file explorer"
            ]

            requested_application = next(
                (
                    app for app in application_names
                    if app in command_lower
                ),
                None
            )

            if requested_application and any(
                word in command_lower
                for word in ["open", "launch", "start"]
            ):
                understanding["intent"] = "task"
                understanding["platform"] = "computer"
                understanding["actions"] = [
                    f"Open {requested_application}"
                ]

            # Detect LinkedIn draft commands.

            is_linkedin_draft_request = (
                "linkedin" in command_lower
                and any(
                    word in command_lower
                    for word in ["draft", "post", "publish"]
                )
            )

            if is_linkedin_draft_request:

                understanding["intent"] = "task"

                if any(word in command_lower for word in [
                    "review", "check", "analyze", "evaluate"
                ]):
                    understanding["actions"] = [
                        "Review the latest LinkedIn draft"
                    ]

                elif any(word in command_lower for word in [
                    "improve", "edit", "refine", "rewrite"
                ]):
                    understanding["actions"] = [
                        "Improve the latest LinkedIn draft"
                    ]

                elif publishing_requested:
                    understanding["actions"] = [
                        "Publish the latest LinkedIn draft"
                    ]

                elif any(word in command_lower for word in [
                    "create", "write", "draft", "generate", "prepare"
                ]):
                    understanding["actions"] = [
                        f"Generate a LinkedIn draft based on: {command}"
                    ]

            understanding["requires_approval"] = (
                publishing_requested
                or (
                    not negative_publishing
                    and any(
                        phrase in command_lower
                        for phrase in [
                            "send a message",
                            "delete the file",
                            "delete this file"
                        ]
                    )
                )
            )

            if understanding["intent"] not in ["chat", "task"]:
                understanding["intent"] = "task"
                
            if understanding["intent"] == "chat":
                understanding["platform"] = "none"

            return understanding

        except Exception as error:

            return {
                "goal": command,
                "intent": "unknown",
                "platform": "none",
                "actions": [],
                "requires_approval": False,
                "error": str(error)
            }