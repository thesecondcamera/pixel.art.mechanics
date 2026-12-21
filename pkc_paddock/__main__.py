import sys

if sys.version_info < (3, 11):
    sys.exit("Serve Python 3.11 o più recente: scaricalo da https://www.python.org/downloads/")

from .cli import main  # noqa: E402

sys.exit(main())
