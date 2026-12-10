"""Expected failures. Callers map these to CLI exit codes and HTTP status, not tracebacks."""


class QuarterdeckError(Exception):
    """Base error for expected failures."""


class UnknownAccountError(QuarterdeckError):
    def __init__(self, account_id: str) -> None:
        super().__init__(f"Unknown account '{account_id}'.")
        self.account_id = account_id


class UnknownQuarterError(QuarterdeckError):
    def __init__(self, quarter: str) -> None:
        super().__init__(f"Unknown quarter '{quarter}'.")
        self.quarter = quarter


class DataQualityError(QuarterdeckError):
    """A fixture or API payload breaks an invariant the engine relies on."""


class ConnectorNotConfigured(QuarterdeckError):
    """A live adapter was requested without the credentials it needs."""


class GroundingError(QuarterdeckError):
    """Narrative text contains a number that is not in the metric ledger."""

    def __init__(self, violations: list[str]) -> None:
        self.violations = violations
        preview = ", ".join(violations[:8])
        super().__init__(f"Ungrounded numbers: {preview}")
