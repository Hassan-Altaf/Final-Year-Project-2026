"""Haversine distance + centroid (no PostGIS)."""

from geo_priority_service.services.distance import centroid, haversine_m


def test_zero_distance() -> None:
    assert haversine_m(31.5, 74.35, 31.5, 74.35) == 0


def test_one_degree_is_about_111km() -> None:
    # One degree of arc on the mean-radius sphere ≈ 111.19 km.
    assert abs(haversine_m(0, 0, 0, 1) - 111_195) < 250
    assert abs(haversine_m(0, 0, 1, 0) - 111_195) < 250


def test_small_offset_is_about_111m() -> None:
    # 0.001° of latitude ≈ 111 m — the scale that matters for the 500 m radius.
    d = haversine_m(31.5, 74.35, 31.501, 74.35)
    assert 100 < d < 125


def test_centroid_mean() -> None:
    assert centroid([(0.0, 0.0), (2.0, 2.0), (4.0, 4.0)]) == (2.0, 2.0)
