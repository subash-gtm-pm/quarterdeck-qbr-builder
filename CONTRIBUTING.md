# Contributing

Quarterdeck is a portfolio project. Issues and pull requests are welcome when they keep the ledger honest.

## Setup

```bash
python3 -m pip install -e ".[dev]"
make test
make lint
```

Python 3.11 or newer. The CI job uses 3.12.

## Rules for a change

- A new number on a slide needs a `MetricRecord`: name, unit, source, formula, and inputs.
- Do not put a bare digit in narrative copy. Format it with `format_metric`.
- Fixtures stay synthetic. New accounts need `synthetic: true` and a `.example` email.
- Run `make ci` before you open a pull request. That is ruff and pytest.
- If you change a formula, update `docs/roi-methodology.md` and the locked test in `tests/test_roi.py`.

## Commits

Use a short imperative subject line. The body should say which metric or slide changed.

## Pull requests

Fill in the template. Include the pytest line you ran. If the change touches a slide, say whether the layout audit was clean.
