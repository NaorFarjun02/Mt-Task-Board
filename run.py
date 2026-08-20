"""Entry point for a frozen build; `python -m app` is the equivalent from source."""
from app.__main__ import main

raise SystemExit(main())
