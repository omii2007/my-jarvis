
import json
import urllib.request
import urllib.error


class TaskUnderstanding:

    def __init__(self, model="qwen2.5:3b"):
        self.model = model
        self.api_url = "http://localhost:11434/api/chat"

    def understand(self, command):

        system_prompt = """
You are the task understanding engine of JARVIS.

Analyze the user's request and return ONLY valid JSON.

Use this exact structure:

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
3. Understand any topic or daily activity the user mentions.
4. Never assume the topic is AI.
5. Never invent personal experiences, achievements or facts.
6. Creating, writing, generating and editing drafts
   do not require approval.
7. Publishing, sending messages and deleting files
   require approval.
8. NEVER add a publishing action unless the user
   explicitly requests publishing.
9. Asking to create a LinkedIn post means creating
   a draft, NOT publishing it.
10. Do not add unnecessary actions.
11. If the request is ordinary conversation,
    classify it as chat.
12. Return valid JSON only.

PUBLISHING EXAMPLES:

User: Create a LinkedIn post about Python.
Actions: Generate a LinkedIn draft.

User: I learned Python today. Write a post about it.
Actions: Generate a LinkedIn draft about learning Python.

User: Publish my LinkedIn draft.
Actions: Publish the LinkedIn draft.

User: Help me improve my LinkedIn post.
Actions: Review and improve the LinkedIn draft.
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
            "format": "json"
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
            understanding = json.loads(ai_response)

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

            if understanding["intent"] == "unknown":
                understanding["intent"] = "task"

            if understanding["intent"] not in ["chat", "task"]:
                understanding["intent"] = "task"

            if not isinstance(understanding["actions"], list):
                raise ValueError("Actions must be a list")

            command_lower = command.lower()

            # Detect explicit publishing requests while respecting negative intent.
            negative_publishing_phrases = [
                "don't publish",
                "do not publish",
                "dont publish",
                "never publish",
                "don't post",
                "do not post",
                "dont post",
                "never post",
                "don't upload",
                "do not upload",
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
                        "publish it",
                        "share it publicly",
                        "upload it"
                    ]
                )
            )

            # Never allow the AI to invent publishing permission.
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
                
            
                        # Deterministic handling of application launch commands.
            application_names = [
                "notepad",
                "calculator",
                "chrome",
                "vscode",
                "code editor",
                "vs code",
                "visual studio code"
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


            # Deterministic handling of LinkedIn draft commands.
            is_linkedin_draft_request = (
                "linkedin" in command_lower
                and any(
                    word in command_lower
                    for word in ["draft", "post", "publish"]
                )
            )

            if is_linkedin_draft_request:

                understanding["intent"] = "task"

                # Review takes priority over improvement.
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

            # Approval is determined by explicit user intent,
            # not by the language model's prediction.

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
