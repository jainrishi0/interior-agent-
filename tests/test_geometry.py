import pytest

from ii import geometry as g


def test_unit_conversion():
    assert g.convert(900, "mm", "m") == pytest.approx(0.9)
    assert g.convert(1, "ft", "mm") == pytest.approx(304.8)


def test_polygon_area():
    sq = [(0, 0), (4000, 0), (4000, 3000), (0, 3000)]
    assert g.polygon_area_m2(sq, "mm") == pytest.approx(12.0)
    assert g.polygon_area_m2([(0, 0), (2, 0), (0, 2)]) == pytest.approx(2.0)


def test_point_in_polygon():
    sq = [(0, 0), (4, 0), (4, 4), (0, 4)]
    assert g.point_in_polygon((2, 2), sq) and g.point_in_polygon((4, 2), sq)
    assert not g.point_in_polygon((5, 2), sq)


def test_capacity_and_required_area():
    assert g.planning_capacity(180, 1.5) == 120
    assert g.planning_capacity(179.9, 1.5) == 119
    assert g.required_area(120, 1.5) == pytest.approx(180)


def test_collision_detection():
    assert g.bbox_overlap((0, 0, 2, 2), (1, 1, 3, 3))
    assert not g.bbox_overlap((0, 0, 2, 2), (2, 0, 4, 2))  # touching is fine
    assert g.bbox_inside_polygon((1, 1, 2, 2), [(0, 0), (4, 0), (4, 4), (0, 4)])
    assert not g.bbox_inside_polygon((3, 3, 5, 5), [(0, 0), (4, 0), (4, 4), (0, 4)])


def test_waste_rounded_to_package():
    gross, packs, ordered = g.quantity_with_waste(100, 10, 12)
    assert gross == pytest.approx(110) and packs == 10 and ordered == 120
    assert g.quantity_with_waste(24, 0, 12)[1] == 2
