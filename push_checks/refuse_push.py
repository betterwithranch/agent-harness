import os
import sys
from pathlib import Path

from missing_prerequisites import OLD_GIT, MissingPrerequisites
from notice import NOTICE_VARIABLE, Notice


def main() -> None:
    notice = Notice(Path(os.environ[NOTICE_VARIABLE]))
    sys.exit(MissingPrerequisites((OLD_GIT,)).refuse(notice))


if __name__ == "__main__":
    main()
