from app.providers.base import MetricProvider


class FakeProvider:
    name = "fake"
    timeout_s = 1.0

    async def collect(self):  # type: ignore[no-untyped-def]
        return {"value": 42}

    def available(self) -> bool:
        return True

    # Cas dégradé : provider indisponible -> collecte partielle avec None


class UnavailableProvider:
    name = "unavailable"
    timeout_s = 1.0

    async def collect(self):  # type: ignore[no-untyped-def]
        return {"value": None}

    def available(self) -> bool:
        return False


def test_provider_protocol_conformance() -> None:
    assert isinstance(FakeProvider(), MetricProvider)
    assert isinstance(UnavailableProvider(), MetricProvider)


def test_unavailable_provider_never_raises() -> None:
    provider = UnavailableProvider()
    assert provider.available() is False
