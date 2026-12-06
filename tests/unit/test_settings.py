"""Tests for project settings."""

from django.conf import settings


class TestSettings:
    """Checks of project settings."""

    def test_database_is_sqlite(self) -> None:
        """The project uses the SQLite backend built into Django."""
        assert settings.DATABASES["default"]["ENGINE"].endswith("sqlite3")

    def test_english_is_the_only_language(self) -> None:
        """Translations are disabled and the language is English."""
        assert settings.LANGUAGE_CODE == "en-us"
        assert settings.USE_I18N is False
