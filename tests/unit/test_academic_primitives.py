import pytest

from glsketch.codegen import generate_code
from glsketch.domain import ObjectKind, Point, Scene, SceneObject
from glsketch.parsing import parse_code


@pytest.mark.parametrize(
    ("kind", "primitive"),
    [
        (ObjectKind.POINTS, "GL_POINTS"),
        (ObjectKind.TRIANGLE_STRIP, "GL_TRIANGLE_STRIP"),
        (ObjectKind.QUAD_STRIP, "GL_QUAD_STRIP"),
    ],
)
def test_advanced_academic_primitives_generate_and_parse(kind, primitive) -> None:
    obj = SceneObject.create(
        kind,
        [Point(10, 10), Point(10, 30), Point(30, 10), Point(30, 30)],
    )
    code = generate_code(Scene(objects=[obj]))
    assert f"glBegin({primitive})" in code
    result = parse_code(code)
    assert result.valid and result.scene
    assert result.scene.objects[0].kind == kind
