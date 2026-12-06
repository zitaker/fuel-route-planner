"""Tests for geometry helpers."""

import numpy as np
import pytest

from src.apps.planner.geo import cumulative_miles, miles_to_chord, to_unit_vectors


class TestGeo:
    """Single scenarios of the geometry helpers."""

    def test_cumulative_miles_one_degree_of_latitude(self) -> None:
        """One degree of latitude is about 69 miles."""
        result = cumulative_miles(np.array([40.0, 41.0]), np.array([-100.0, -100.0]))

        assert result[0] == 0.0
        assert result[1] == pytest.approx(69.09, abs=0.1)

    def test_chord_matches_unit_vector_distance(self) -> None:
        """A point ``miles`` away is exactly one chord away on the unit sphere."""
        a = to_unit_vectors(np.array([40.0]), np.array([-100.0]))[0]
        b = to_unit_vectors(np.array([41.0]), np.array([-100.0]))[0]

        assert float(np.linalg.norm(a - b)) == pytest.approx(
            miles_to_chord(69.09), abs=1e-3
        )
