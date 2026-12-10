"""`python -m quarterdeck` entry. Keeps the CLI import off the package root."""

from quarterdeck.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
