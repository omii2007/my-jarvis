class TaskExecutor:

    def __init__(self, tool_registry, approval_manager):
        self.tool_registry = tool_registry
        self.approval_manager = approval_manager

    def execute(self, plan, approved_actions=None, user_command=""):

        if approved_actions is None:
            approved_actions = set()

        results = []

        for step in plan:

            action = step["action"]
            
            print("DEBUG ACTION:", action)
            print("DEBUG COMMAND:", step.get("command"))

            if action == "unknown_action":

                step["status"] = "failed"

                results.append({
                    "action": action,
                    "status": "failed",
                    "message": "Unknown action. Execution blocked."
                })

                continue

            # Check approval
            approved, message = self.approval_manager.check_approval(
                action,
                approved=action in approved_actions
            )

            if not approved:

                step["status"] = "approval_required"

                results.append({
                    "action": action,
                    "status": "approval_required",
                    "message": message
                })

                continue

            # Find registered tool
            tool = self.tool_registry.get_tool(action)

            if tool is None:

                step["status"] = "failed"

                results.append({
                    "action": action,
                    "status": "failed",
                    "message": "No execution tool registered."
                })

                continue
            
            print("DEBUG REGISTERED TOOL:", self.tool_registry.get_tool(action))

            # Execute tool
            success, result = self.tool_registry.execute(
                action,
                command=step.get("command", user_command)
            )

            step["status"] = "completed" if success else "failed"

            results.append({
                "action": action,
                "status": step["status"],
                "message": str(result)
            })

        return results
