import os
import sys
from pathlib import Path

from notice import Notice
from shortfall import OLD_GIT


def main() -> None:
    Notice(Path(os.environ["AGENT_HARNESS_NOTICE"])).leave(OLD_GIT.message)
    sys.exit(f"Push blocked: {OLD_GIT.message} Tell the user.")


if __name__ == "__main__":
    main()
