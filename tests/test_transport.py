import asyncio
import json
import shutil
import ssl
import subprocess
import tempfile
import unittest
from pathlib import Path

from quantum_mesh.protocol import Packet
from quantum_mesh.transport import (
    TlsTcpServer,
    connect_tls,
    decode_packet,
    encode_packet,
)


class TransportCodecTests(unittest.TestCase):
    def test_packet_frame_round_trip_and_malformed_frame_rejection(self):
        packet = Packet.create("node-a", "node-b", b"frame payload")
        frame = encode_packet(packet)
        restored = decode_packet(frame[4:])
        self.assertEqual(restored, packet)
        with self.assertRaises(ValueError):
            decode_packet(b"not json")
        with self.assertRaises(ValueError):
            decode_packet(b"")
        document = json.loads(frame[4:])
        document["protocol_version"] = 2
        with self.assertRaises(ValueError):
            decode_packet(json.dumps(document).encode("utf-8"))

    def test_server_rejects_non_mutual_tls_context(self):
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        with self.assertRaises(ValueError):
            TlsTcpServer(context, lambda _connection: None)


@unittest.skipUnless(shutil.which("openssl"), "OpenSSL is required for local TLS certificates")
class MutualTlsLoopbackTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls._directory = tempfile.TemporaryDirectory()
        cls._paths = Path(cls._directory.name)
        cls._create_certificate("ca", "/CN=QuantumMesh Test CA", "")
        cls._create_certificate(
            "server", "/CN=localhost",
            "subjectAltName=IP:127.0.0.1\nextendedKeyUsage=serverAuth\n",
        )
        cls._create_certificate("client", "/CN=mesh-client", "extendedKeyUsage=clientAuth\n")

    @classmethod
    def tearDownClass(cls):
        cls._directory.cleanup()

    @classmethod
    def _create_certificate(cls, name: str, subject: str, extensions: str) -> None:
        key = cls._paths / f"{name}.key"
        cert = cls._paths / f"{name}.crt"
        if name == "ca":
            command = [
                "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                "-keyout", str(key), "-out", str(cert), "-days", "2",
                "-subj", subject, "-addext", "basicConstraints=critical,CA:TRUE",
                "-addext", "keyUsage=critical,keyCertSign,cRLSign",
            ]
            subprocess.run(command, check=True, capture_output=True)
            return

        csr = cls._paths / f"{name}.csr"
        subprocess.run(
            ["openssl", "req", "-newkey", "rsa:2048", "-nodes", "-keyout",
             str(key), "-out", str(csr), "-subj", subject],
            check=True,
            capture_output=True,
        )
        extension_file = cls._paths / f"{name}.ext"
        extension_file.write_text(extensions, encoding="utf-8")
        command = [
            "openssl", "x509", "-req", "-in", str(csr), "-CA",
            str(cls._paths / "ca.crt"), "-CAkey", str(cls._paths / "ca.key"),
            "-CAcreateserial" if not (cls._paths / "ca.srl").exists() else "-CAserial",
        ]
        if (cls._paths / "ca.srl").exists():
            command.append(str(cls._paths / "ca.srl"))
        command.extend([
            "-days", "2", "-sha256", "-extfile", str(extension_file),
            "-out", str(cert),
        ])
        subprocess.run(command, check=True, capture_output=True)

    def _server_context(self) -> ssl.SSLContext:
        context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
        context.load_cert_chain(self._paths / "server.crt", self._paths / "server.key")
        context.load_verify_locations(cafile=self._paths / "ca.crt")
        context.verify_mode = ssl.CERT_REQUIRED
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        return context

    def _client_context(self) -> ssl.SSLContext:
        context = ssl.create_default_context(cafile=str(self._paths / "ca.crt"))
        context.load_cert_chain(self._paths / "client.crt", self._paths / "client.key")
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        return context

    async def test_mutual_tls_transmits_validated_packet_over_loopback(self):
        received = []
        fingerprints = []
        event = asyncio.Event()

        async def handle(connection):
            fingerprints.append(connection.peer_certificate_sha256)
            packet = await connection.receive_packet()
            received.append(packet)
            event.set()

        server = TlsTcpServer(self._server_context(), handle)
        connection = None
        try:
            host, port = await server.start()
            connection = await connect_tls(host, port, self._client_context())
            packet = Packet.create("client", "server", b"TLS loopback")
            await connection.send_packet(packet)
            await asyncio.wait_for(event.wait(), timeout=5)
            self.assertEqual(received, [packet])
            self.assertIsNotNone(fingerprints[0])
            self.assertEqual(len(fingerprints[0]), 64)

            no_certificate_context = ssl.create_default_context(
                cafile=str(self._paths / "ca.crt")
            )
            with self.assertRaises(ssl.SSLError):
                await connect_tls(host, port, no_certificate_context)
        finally:
            if connection is not None:
                await connection.close()
            await server.close()


if __name__ == "__main__":
    unittest.main()
