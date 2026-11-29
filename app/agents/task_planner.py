class TaskPlanner:

    def plan(self, understanding, user_command=""):
        
        plan = []

        actions = understanding.get("actions", [])

        for action_text in actions:

            text = action_text.lower()

                        # Identify the correct action

            if any(word in text for word in [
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

            elif any(word in text for word in [
                "generate", "create", "write", "compose", "draft"
            ]):
                action_id = "create_linkedin_draft"

            elif any(word in text for word in [
                "research", "investigate", "brainstorm"
            ]):
                action_id = "research_topic"

            elif any(word in text for word in [
                "format", "structure", "organize"
            ]):
                action_id = "format_linkedin_post"

            else:
                action_id = "unknown_action"
            # Add action to the execution plan
            plan.append({
            "step": len(plan) + 1,
            "action": action_id,
            "description": action_text,
            "command": user_command,
            "status": "pending"
                })

        return plan
