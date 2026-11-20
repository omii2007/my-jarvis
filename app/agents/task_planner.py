
class TaskPlanner:

    def plan(self, command):

        command = command.lower().strip()

        if "linkedin" in command and any(
            word in command
            for word in ["open", "launch", "go to", "visit"]
        ):
            return [
                "Understand the request: Open LinkedIn",
                "Select the approved browser action",
                "Open LinkedIn in the default browser",
                "Report the execution result"
            ]

        return []

    def can_execute(self, command):
        return bool(self.plan(command))
