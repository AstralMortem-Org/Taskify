import asyncio

import pytest

from boards.infrastructure.webhook_sender import PinnedWebhookSender, is_public


@pytest.mark.parametrize(
    "address",
    [
        "127.0.0.1",
        "10.1.2.3",
        "172.17.0.1",
        "192.168.0.1",
        "169.254.169.254",
        "100.64.0.1",
        "0.0.0.0",
        "224.0.0.1",
        "::1",
        "::",
        "fe80::1",
        "fd00::1",
        "::ffff:127.0.0.1",
        "::ffff:10.0.0.1",
        "64:ff9b::7f00:1",
        "2002:7f00:1::",
    ],
)
def test_refuses_what_is_not_on_the_internet(address):
    assert not is_public(address)


@pytest.mark.parametrize("address", ["1.1.1.1", "2606:4700:4700::1111"])
def test_lets_public_addresses_through(address):
    assert is_public(address)


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost/x",
        "http://127.0.0.1:8000",
        "http://2130706433/",
        "http://[::1]/",
        "http://0x7f.1/",
        "ftp://1.1.1.1/",
    ],
)
async def test_refuses_urls_that_lead_inside(url):
    sender = PinnedWebhookSender()
    assert not await sender.is_allowed(url)
    result = await sender.send(url, b"{}", {})
    assert result.error == "Not a public address"


async def test_refuses_a_name_with_any_private_address(monkeypatch):
    async def resolve(*_, **__):
        return [(0, 0, 0, "", ("1.1.1.1", 80)), (0, 0, 0, "", ("10.0.0.1", 80))]

    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", resolve)
    assert not await PinnedWebhookSender().is_allowed("http://example.com")


async def test_connects_to_the_checked_address_and_follows_no_redirect(monkeypatch):
    seen = []

    async def answer(reader, writer):
        seen.append(await reader.readuntil(b"\r\n\r\n"))
        writer.write(b"HTTP/1.1 302 Found\r\nLocation: http://10.0.0.1/\r\n\r\n")
        await writer.drain()
        writer.close()

    server = await asyncio.start_server(answer, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    sender = PinnedWebhookSender()

    async def checked(_):
        return "127.0.0.1"

    monkeypatch.setattr(sender, "_resolve", checked)
    result = await sender.send(f"http://name.invalid:{port}/hook", b"{}", {})
    server.close()
    assert result.status == 302
    assert result.error == "Answered 302"
    assert f"name.invalid:{port}".encode() in seen[0]
