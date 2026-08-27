import tomllib
from pathlib import Path

from glsketch import __version__
from glsketch.version import display_version


def test_pyproject_and_ui_share_the_version_module() -> None:
    root = Path(__file__).parents[2]
    pyproject = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    assert "version" not in pyproject["project"]
    assert "version" in pyproject["project"]["dynamic"]
    assert pyproject["tool"]["hatch"]["version"]["path"] == "src/glsketch/version.py"
    assert display_version() == __version__ == "1.2.1"
