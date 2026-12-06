"""Tests for city name normalization."""

import pytest

from src.apps.fuel.normalize import city_key


class TestCityKey:
    """Tests of ``city_key``."""

    @pytest.mark.parametrize(
        ("left", "right"),
        [
            ("Du Bois", "DuBois"),
            ("Dover Foxcroft", "Dover-Foxcroft"),
            ("Saint Louis", "St. Louis"),
            ("Mount Vernon", "Mt Vernon"),
            ("  Effingham   ", "effingham"),
        ],
    )
    def test_spellings_share_a_key(self, left: str, right: str) -> None:
        """Different spellings of a city produce the same key."""
        assert city_key(left) == city_key(right)

    def test_different_cities_differ(self) -> None:
        """Distinct cities keep distinct keys."""
        assert city_key("Dallas") != city_key("Dalton")
