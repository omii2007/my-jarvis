class ToolRegistry:

    def __init__(self):

        self.tools = {}

    def register(self, name, function, description):

        self.tools[name] = {
            "function": function,
            "description": description
        }

    def get_tool(self, name):

        return self.tools.get(name)

    def list_tools(self):

        return {
            name: tool["description"]
            for name, tool in self.tools.items()
        }

    def execute(self, name, **kwargs):

        tool = self.get_tool(name)

        if tool is None:
            return False, f"Tool not found: {name}"

        try:
            result = tool["function"](**kwargs)

            return True, result

        except Exception as error:

            return False, str(error)