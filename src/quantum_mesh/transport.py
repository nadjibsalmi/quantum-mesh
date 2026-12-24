"""Authenticated TLS/TCP framing for desktop prototypes.

Callers must provide mutually trusted certificate contexts. This adapter
provides classical TLS only; it does not provide post-quantum key exchange.
"""

from __future__ import annotations

import asyncio
import base64
import binascii
import hashlib
import inspect
import json
import ssl
import struct
from collections.abc import Awaitable, Callable

from .protocol import MAX_PAYLOAD_BYTES, Packet

MAX_FRAME_BYTES = 128 * 1024
_HEADER = struct.Struct("!I")
_FIELDS = {
    "packet_id", "source", "destination", "created_at", "expires_at",
    "hop_limit", "payload", "priority", "auth_tag", "protocol_version",
}


def encode_packet(packet: Packet) -> bytes:
    packet.validate()
    document = {
        "protocol_version": packet.protocol_version,
        "packet_id": packet.packet_id,
        "source": packet.source,
        "destination": packet.destination,
        "created_at": packet.created_at,
        "expires_at": packet.expires_at,
        "hop_limit": packet.hop_limit,
        "payload": base64.b64encode(packet.payload).decode("ascii"),
        "priority": packet.priority,
        "auth_tag": base64.b64encode(packet.auth_tag).decode("ascii"),
    }
    body = json.dumps(document, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if not body or len(body) > MAX_FRAME_BYTES:
        raise ValueError("encoded packet exceeds the maximum frame size")
    return _HEADER.pack(len(body)) + body


def decode_packet(body: bytes) -> Packet:
    if not body or len(body) > MAX_FRAME_BYTES:
        raise ValueError("invalid packet frame size")
    try:
        document = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("packet frame is not valid UTF-8 JSON") from exc
    if not isinstance(document, dict) or set(document) != _FIELDS:
        raise ValueError("packet frame fields do not match protocol version 1")
    try:
        payload = base64.b64decode(document["payload"], validate=True)
        auth_tag = base64.b64decode(document["auth_tag"], validate=True)
        packet = Packet(
            packet_id=document["packet_id"],
            source=document["source"],
            destination=document["destination"],
            created_at=document["created_at"],
            expires_at=document["expires_at"],
            hop_limit=document["hop_limit"],
            payload=payload,
            priority=document["priority"],
            auth_tag=auth_tag,
            protocol_version=document["protocol_version"],
        )
    except (KeyError, TypeError, ValueError, binascii.Error) as exc:
        raise ValueError("packet frame contains invalid field values") from exc
    if len(payload) > MAX_PAYLOAD_BYTES:
        raise ValueError("packet payload exceeds the configured size limit")
    packet.validate()
    return packet


def _validate_client_context(context: ssl.SSLContext) -> None:
    if context.verify_mode != ssl.CERT_REQUIRED or not context.check_hostname:
        raise ValueError("client TLS context must verify the server certificate and hostname")
    if context.minimum_version < ssl.TLSVersion.TLSv1_2:
        raise ValueError("TLS 1.2 or newer is required")


def _validate_server_context(context: ssl.SSLContext) -> None:
    if context.verify_mode != ssl.CERT_REQUIRED:
        raise ValueError("server TLS context must require a client certificate")
    if context.minimum_version < ssl.TLSVersion.TLSv1_2:
        raise ValueError("TLS 1.2 or newer is required")


class TransportConnection:
    """Length-framed packet stream over an already authenticated TLS channel."""

    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self._reader = reader
        self._writer = writer
        self._write_lock = asyncio.Lock()
        ssl_object = writer.get_extra_info("ssl_object")
        peer_certificate = (ssl_object.getpeercert(binary_form=True)
                            if ssl_object is not None else None)
        self.peer_certificate_sha256 = (
            hashlib.sha256(peer_certificate).hexdigest() if peer_certificate else None
        )

    async def send_packet(self, packet: Packet) -> None:
        frame = encode_packet(packet)
        async with self._write_lock:
            self._writer.write(frame)
            await self._writer.drain()

    async def receive_packet(self) -> Packet | None:
        try:
            header = await self._reader.readexactly(_HEADER.size)
        except asyncio.IncompleteReadError as exc:
            if not exc.partial:
                return None
            raise ValueError("truncated packet frame header") from exc
        (size,) = _HEADER.unpack(header)
        if not 1 <= size <= MAX_FRAME_BYTES:
            raise ValueError("packet frame length is outside the configured bounds")
        try:
            body = await self._reader.readexactly(size)
        except asyncio.IncompleteReadError as exc:
            raise ValueError("truncated packet frame body") from exc
        return decode_packet(body)

    async def close(self) -> None:
        self._writer.close()
        try:
            await self._writer.wait_closed()
        except (ConnectionError, ssl.SSLError):
            pass


PacketHandler = Callable[[TransportConnection], Awaitable[None] | None]


class TlsTcpServer:
    def __init__(self, context: ssl.SSLContext, handler: PacketHandler) -> None:
        _validate_server_context(context)
        self._context = context
        self._handler = handler
        self._server: asyncio.AbstractServer | None = None

    async def start(self, host: str = "127.0.0.1", port: int = 0) -> tuple[str, int]:
        if self._server is not None:
            raise RuntimeError("server is already started")
        self._server = await asyncio.start_server(
            self._handle_connection, host, port, ssl=self._context,
            limit=MAX_FRAME_BYTES + _HEADER.size,
        )
        socket = self._server.sockets[0]
        address = socket.getsockname()
        return str(address[0]), int(address[1])

    async def _handle_connection(self, reader: asyncio.StreamReader,
                                 writer: asyncio.StreamWriter) -> None:
        connection = TransportConnection(reader, writer)
        try:
            result = self._handler(connection)
            if inspect.isawaitable(result):
                await result
        finally:
            await connection.close()

    async def close(self) -> None:
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()
            self._server = None


async def connect_tls(host: str, port: int, context: ssl.SSLContext,
                      *, server_name: str | None = None) -> TransportConnection:
    """Connect using TLS with server verification and a client certificate."""
    _validate_client_context(context)
    if not host or not 1 <= port <= 65535:
        raise ValueError("host and TCP port are required")
    reader, writer = await asyncio.open_connection(
        host, port, ssl=context, server_hostname=server_name or host,
        limit=MAX_FRAME_BYTES + _HEADER.size,
    )
    return TransportConnection(reader, writer)
