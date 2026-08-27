import ast
from pathlib import Path

import pytest

from glsketch.classroom import CLASSROOM_EXAMPLE_SLUGS, CLASSROOM_NAMES, classroom_code
from glsketch.parsing import parse_code


@pytest.mark.parametrize("name", CLASSROOM_NAMES)
def test_classroom_examples_are_safe_compilable_legacy_opengl(name: str) -> None:
    code = classroom_code(name)
    ast.parse(code)
    assert "from OpenGL.GL import *" in code
    assert "from OpenGL.GLU import *" in code
    assert "from OpenGL.GLUT import *" in code
    assert not any(term in code.lower() for term in ("pygame", "turtle", "matplotlib"))
    assert parse_code(code).valid


def test_classroom_examples_cover_current_course_topics() -> None:
    combined = "\n".join(classroom_code(name) for name in CLASSROOM_NAMES)
    for call in (
        "glutTimerFunc",
        "glutPostRedisplay",
        "glutSwapBuffers",
        "glutKeyboardFunc",
        "glutSpecialFunc",
        "glutMouseFunc",
        "glutMotionFunc",
        "glutPassiveMotionFunc",
        "glutBitmapCharacter",
        "glutCreateMenu",
        "glutAddSubMenu",
        "glViewport",
        "gluPerspective",
        "gluLookAt",
        "GL_DEPTH_TEST",
    ):
        assert call in combined


def test_checked_in_classroom_examples_match_app_templates() -> None:
    root = Path(__file__).resolve().parents[2]
    for name, slug in CLASSROOM_EXAMPLE_SLUGS.items():
        source = (root / "examples" / slug / f"{slug}.py").read_text(encoding="utf-8")
        assert source == classroom_code(name)
        ast.parse(source)
