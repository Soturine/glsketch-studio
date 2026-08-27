from pathlib import Path


def test_development_runner_uses_editable_current_source() -> None:
    root = Path(__file__).parents[2]
    installer = (root / "install-windows.cmd").read_text(encoding="utf-8")
    runner = (root / "run-windows.cmd").read_text(encoding="utf-8")
    assert "pip install -e ." in installer
    assert "pip install -e . --no-deps --quiet" in runner
    assert 'pythonw.exe" -m glsketch' in runner


def test_package_version_is_v120() -> None:
    from glsketch import __version__

    assert __version__ == "1.3.0"


def test_windows_packaging_includes_fox_icon_assets() -> None:
    root = Path(__file__).parents[2]
    build = (root / "scripts" / "build_windows.ps1").read_text(encoding="utf-8")
    release = (root / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    for source in (build, release):
        assert "glsketch.ico" in source
        assert "--icon" in source
        assert "--add-data" in source
