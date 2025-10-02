class CommandManager:
    def __init__(self):
        self.commands = []
        self.responses = []

    def load_commands(self, file_path):
        """Loads valid commands from a file, ignoring blank lines and comments."""

        self.commands = []
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                for line in file:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        self.commands.append(line)
        except Exception as e:
            print(f"Error loading commands: {e}")

    def get_commands(self):
        """Returns the list of loaded commands."""
        return self.commands

    def get_responses(self):
        """Returns the list of received responses."""
        return self.responses

    def add_response(self, response):
        """Adds a new response to the list of responses."""
        self.responses.append(response)
