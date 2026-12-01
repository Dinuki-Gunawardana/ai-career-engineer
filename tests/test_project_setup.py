"""Smoke tests for verifying initial project setup."""

import app


def test_app_package_imports() -> None:
    """Verify that the app package can be imported."""
    assert app is not None
