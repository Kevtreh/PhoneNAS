from pathlib import Path

from app.providers.network import CpuFrequencyProvider, NetworkProvider


async def test_network_rates_reset_and_disappearance(tmp_path: Path) -> None:
    net = tmp_path / "net"
    net.mkdir()
    dev = net / "dev"
    now = [0.0]
    provider = NetworkProvider(tmp_path, lambda: now[0])
    assert not provider.available()
    assert (await provider.collect())["rx_bytes_s"] is None
    dev.write_text("wlan0: 100 0 0 0 0 0 0 0 200 0 0 0 0 0 0 0\n")
    assert provider.available()
    assert (await provider.collect())["rx_bytes_s"] is None
    now[0] = 2
    dev.write_text("wlan0: 300 0 0 0 0 0 0 0 600 0 0 0 0 0 0 0\n")
    values = await provider.collect()
    assert values["rx_bytes_s"] == 100
    assert values["tx_bytes_s"] == 200
    now[0] = 4
    dev.write_text("wlan0: 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0\n")
    assert (await provider.collect())["rx_bytes_s"] is None
    now[0] = 6
    dev.write_text("wlan0: invalid\n")
    assert (await provider.collect())["tx_bytes_s"] is None


async def test_cpu_frequency_fixture(tmp_path: Path) -> None:
    provider = CpuFrequencyProvider(tmp_path)
    assert (await provider.collect())["max_mhz"] is None
    for core, value in ((0, "1800000"), (1, "2100000"), (2, "invalid")):
        directory = tmp_path / f"cpu{core}" / "cpufreq"
        directory.mkdir(parents=True)
        (directory / "scaling_cur_freq").write_text(value)
    values = await provider.collect()
    assert values["cpu0_mhz"] == 1800
    assert values["max_mhz"] == 2100
    assert "cpu2_mhz" not in values


async def test_connectivity_mock(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import asyncio

    from app.providers.network import ConnectivityProvider

    net = tmp_path / "net"
    net.mkdir()
    (net / "wireless").write_text("wlan0: 0000 70. -42. -256 0 0\n")
    closed = []

    class Writer:
        def close(self) -> None:
            closed.append(True)

        async def wait_closed(self) -> None:
            pass

    async def connect(host: str, port: int):  # type: ignore[no-untyped-def]
        assert host == "fixture.invalid"
        assert port == 443
        return None, Writer()

    monkeypatch.setattr(asyncio, "open_connection", connect)
    provider = ConnectivityProvider("fixture.invalid", proc=tmp_path)
    assert provider.available()
    values = await provider.collect()
    assert values["wifi_signal_dbm"] == -42
    assert values["tcp_latency_ms"] is not None
    assert closed == [True]

    async def offline(*args):  # type: ignore[no-untyped-def]
        raise TimeoutError

    monkeypatch.setattr(asyncio, "open_connection", offline)
    assert (await provider.collect())["tcp_latency_ms"] is None
    assert (await ConnectivityProvider(proc=tmp_path).collect())["tcp_latency_ms"] is None
