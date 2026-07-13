import pytest

from app.ai.providers.factory import ProviderFactory


@pytest.mark.asyncio
async def test_ollama_health():
    provider = ProviderFactory.get_default()
    # health may be False in CI; ensure call succeeds and returns a bool
    healthy = await provider.health()
    assert isinstance(healthy, bool)
