import pytest

from src import analyzer


@pytest.fixture(autouse=True)
def _cache_limpo():
    analyzer.limpar_cache()
    yield
    analyzer.limpar_cache()
