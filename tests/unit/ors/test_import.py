"""Regression test: the wrapper must work on a fresh interpreter."""

import subprocess
import sys


class TestOrsImport:
    """Single scenarios of importing the ORS wrapper."""

    def test_routing_imports_in_clean_interpreter(self) -> None:
        """``openrouteservice`` fails to import on 3.13 without the wrapper's fix."""
        code = "import src.contrib.routing.client, src.contrib.geocoding.services"
        result = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            env={"DJANGO_SETTINGS_MODULE": "src.conf.settings", "PATH": ""},
            check=False,
        )

        assert result.returncode == 0, result.stderr
