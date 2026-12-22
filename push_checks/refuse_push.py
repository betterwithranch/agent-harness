import os
import sys
from pathlib import Path

from missing_prerequisites import refuse_for_old_git
from notice import NOTICE_VARIABLE, Notice


def main() -> None:
    notice = Notice(Path(os.environ[NOTICE_VARIABLE]))
    sys.exit(refuse_for_old_git(notice))


if __name__ == "__main__":
    main()
