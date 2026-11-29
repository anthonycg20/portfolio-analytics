from api.services.cache import ttl_cache, cache_clear


def test_ttl_cache_reuses_result():
    cache_clear()
    calls = []

    @ttl_cache(ttl_seconds=60)
    def f(x):
        calls.append(x)
        return x * 2

    assert f(3) == 6
    assert f(3) == 6
    assert calls == [3]


def test_ttl_cache_expires():
    cache_clear()
    calls = []

    @ttl_cache(ttl_seconds=0)
    def g():
        calls.append(1)
        return len(calls)

    assert g() == 1
    assert g() == 2


def test_ttl_cache_acepta_argumentos_dict():
    cache_clear()
    calls = []

    @ttl_cache(ttl_seconds=60)
    def h(sectores):
        calls.append(1)
        return len(calls)

    assert h({"Tecnología": "XLK", "Energía": "XLE"}) == 1
    assert h({"Tecnología": "XLK", "Energía": "XLE"}) == 1
    assert calls == [1]
