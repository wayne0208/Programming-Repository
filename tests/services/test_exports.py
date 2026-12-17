"""Export contract tests for the services package."""

import services
from services import conflict_checker


def test_services_exports_conflict_checker() -> None:
    """Verify services.__all__ and public conflict_checker export."""
    assert services.__all__ == ["conflict_checker"]
    assert services.conflict_checker is conflict_checker
