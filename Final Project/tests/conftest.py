"""Every test talks to the offline fake model, never to a real endpoint."""
import pytest

from tests import fake_llm


@pytest.fixture(scope="session", autouse=True)
def fake_model():
    server = fake_llm.start()
    fake_llm.activate(server)
    yield server
    server.shutdown()
