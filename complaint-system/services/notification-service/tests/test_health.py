from cs_common.testing import assert_health_endpoint
from notification_service.main import app


def test_health_ok() -> None:
    assert_health_endpoint(app)
