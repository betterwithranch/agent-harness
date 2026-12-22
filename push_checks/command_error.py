class CommandError(Exception):
    """Holds only the command's name: its arguments can hold the credentials in a remote's URL."""

    def __init__(self, command: str, status: int) -> None:
        super().__init__(f"`{command}` exited with status {status}")
