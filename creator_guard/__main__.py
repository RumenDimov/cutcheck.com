"""Allow `python -I -m creator_guard ...`."""
import sys
from creator_guard.cli import main

if __name__ == "__main__":
    sys.exit(main())
