
class TaskPlanner:

    def plan(self, understanding, user_command=""):

        actions = understanding.get("actions", [])

        if not actions:
            return []

        # Combine research steps into one research operation.
        research_keywords = [
            "research",
            "search",
            "investigate",
            "brainstorm",
            "find examples",
            "explain",
            "study",
            "explore",
            "learn about",
            "information about",
            "look up",
            "find information"
        ]

        if any(
            any(word in action.lower() for word in research_keywords)
            for action in actions
        ):
            return [{
                "step": 1,
                "action": "research_topic",
                "description": understanding.get("goal", user_command),
                "command": user_command,
                "status": "pending"
            }]

        plan = []

        for action_text in actions:

            text = action_text.lower()

            # Application launching
            if any(word in text for word in [
                "open", "launch", "start"
                       ]) and any(app in text for app in [
                "notepad",
                "calculator",
                "chrome",
                "vscode",
                "vs code",
                "visual studio code",
                "code editor",
                "spotify",
                "clock",
                "paint",
                "file explorer"
            ]):
                action_id = "open_application"

            elif any(word in text for word in [
                "publish", "upload", "share publicly"
            ]):
                action_id = "publish_linkedin_post"

            elif any(word in text for word in [
                "review", "check", "analyze", "evaluate"
            ]):
                action_id = "review_linkedin_draft"

            elif any(word in text for word in [
                "improve", "edit", "refine", "rewrite"
            ]):
                action_id = "edit_linkedin_draft"

            elif "linkedin" in text and any(word in text for word in [
                "generate", "create", "write", "compose", "draft"
            ]):
                action_id = "create_linkedin_draft"

            elif any(word in text for word in [
                "format", "structure", "organize"
            ]):
                action_id = "format_linkedin_post"
                
            

            else:
                action_id = "unknown_action"

            plan.append({
                "step": len(plan) + 1,
                "action": action_id,
                "description": action_text,
                "command": user_command,
                "status": "pending"
            })

        return plan