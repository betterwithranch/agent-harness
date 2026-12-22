import os
import sys
from pathlib import Path

from missing_prerequisites import MissingPrerequisites, Prerequisite
from notice import NOTICE_VARIABLE, Notice


def main() -> None:
    notice = Notice(Path(os.environ[NOTICE_VARIABLE]))
    sys.exit(MissingPrerequisites((Prerequisite.GIT,)).refuse(notice))


if __name__ == "__main__":
    main()
