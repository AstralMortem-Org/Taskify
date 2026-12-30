import asyncio
import ipaddress
import socket
from collections.abc import Mapping

import httpx

from boards.application.ports.webhook_sender import IWebhookSender, SendResult

_TIMEOUT = 10
# Public by their number, but they lead to an IPv4 address of anybody's choice.
_TRANSLATED = [
    ipaddress.ip_network(network)
    for network in ("64:ff9b::/96", "2002::/16", "2001::/32")
]


def is_public(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        elif any(ip in network for network in _TRANSLATED):
            return False
    return ip.is_global and not ip.is_multicast


class PinnedWebhookSender(IWebhookSender):
    """Resolves the name once, checks the address and connects to that very address.

    Were the name resolved again to connect, it could lead elsewhere by then.
    """

    async def is_allowed(self, url: str) -> bool:
        return await self._resolve(httpx.URL(url)) is not None

    async def send(
        self, url: str, body: bytes, headers: Mapping[str, str]
    ) -> SendResult:
        target = httpx.URL(url)
        try:
            async with asyncio.timeout(_TIMEOUT):
                address = await self._resolve(target)
                if address is None:
                    return SendResult(None, "Not a public address")
                status = await self._post(target, address, body, headers)
        except TimeoutError, httpx.TimeoutException:
            return SendResult(None, "No answer in time")
        except httpx.HTTPError, OSError:
            return SendResult(None, "Could not connect")
        # A redirect is not followed: it could lead inside.
        return SendResult(status, None if 200 <= status < 300 else f"Answered {status}")

    async def _post(
        self, target: httpx.URL, address: str, body: bytes, headers: Mapping[str, str]
    ) -> int:
        name = target.raw_host.decode()
        # No proxies from the environment either.
        async with (
            httpx.AsyncClient(trust_env=False, timeout=_TIMEOUT) as client,
            client.stream(
                "POST",
                target.copy_with(host=address),
                content=body,
                headers={**headers, "Host": target.netloc.decode()},
                extensions={"sni_hostname": name},  # the certificate is for the name
            ) as response,
        ):
            return response.status_code

    async def _resolve(self, url: httpx.URL) -> str | None:
        if url.scheme not in ("http", "https") or not url.host:
            return None
        port = url.port or (443 if url.scheme == "https" else 80)
        try:
            found = await asyncio.get_running_loop().getaddrinfo(
                url.raw_host.decode().strip("[]"), port, type=socket.SOCK_STREAM
            )
        except OSError, UnicodeError:
            return None
        addresses = [str(item[4][0]) for item in found]
        if not addresses or not all(is_public(address) for address in addresses):
            return None
        return addresses[0]
