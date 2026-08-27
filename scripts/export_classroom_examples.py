from __future__ import annotations

from pathlib import Path

from glsketch.classroom import CLASSROOM_EXAMPLE_SLUGS, classroom_code

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    for name, slug in CLASSROOM_EXAMPLE_SLUGS.items():
        target = ROOT / "examples" / slug
        target.mkdir(parents=True, exist_ok=True)
        (target / f"{slug}.py").write_text(classroom_code(name), encoding="utf-8")
        status = "experimental e isolado do editor 2D" if slug == "3d_basico" else "suportado"
        (target / "README.md").write_text(
            f"# {name}\n\n"
            "Exemplo acadêmico Legacy OpenGL gerado e mantido pelo GLSketch Studio. "
            f"Status: **{status}**.\n\n"
            f"Execute com `python {slug}.py` após instalar PyOpenGL/GLUT.\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
