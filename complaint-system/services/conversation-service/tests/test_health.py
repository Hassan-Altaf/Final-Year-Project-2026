from conversation_service.main import app
from cs_common.testing import assert_health_endpoint


def test_health_ok() -> None:
    assert_health_endpoint(app)
