from pathlib import Path


def test_development_runner_uses_editable_current_source() -> None:
    root = Path(__file__).parents[2]
    installer = (root / "install-windows.cmd").read_text(encoding="utf-8")
    runner = (root / "run-windows.cmd").read_text(encoding="utf-8")
    assert "pip install -e ." in installer
    assert "pip install -e . --no-deps --quiet" in runner
    assert 'pythonw.exe" -m glsketch' in runner


def test_package_version_is_v110() -> None:
    from glsketch import __version__

    assert __version__ == "1.1.0"
