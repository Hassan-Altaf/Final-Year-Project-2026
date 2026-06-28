"""Bounding-box prefilter math (geo-priority refines with precise haversine)."""

from complaint_service.repositories.complaint_repo import bounding_box


def test_bbox_contains_centre() -> None:
    min_lat, max_lat, min_lng, max_lng = bounding_box(31.5, 74.35, 500)
    assert min_lat < 31.5 < max_lat
    assert min_lng < 74.35 < max_lng


def test_bbox_latitude_half_height_is_radius() -> None:
    min_lat, max_lat, _, _ = bounding_box(31.5, 74.35, 500)
    half_deg = (max_lat - min_lat) / 2
    assert abs(half_deg - 500 / 111_320) < 1e-9


def test_bbox_longitude_widens_with_latitude() -> None:
    # A degree of longitude shrinks toward the poles, so the lng box is wider than lat.
    _, _, min_lng, max_lng = bounding_box(60.0, 10.0, 500)
    min_lat, max_lat, _, _ = bounding_box(60.0, 10.0, 500)
    assert (max_lng - min_lng) > (max_lat - min_lat)
