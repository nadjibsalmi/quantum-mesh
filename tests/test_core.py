import tempfile
import unittest
from pathlib import Path
from quantum_mesh.network import Mesh, GatewayRegistry, simulate
from quantum_mesh.protocol import Packet
from quantum_mesh.security import tag, verify
from quantum_mesh.storage import MessageStore


class CoreTests(unittest.TestCase):
    def test_multihop_route_and_duplicate_suppression(self):
        mesh = Mesh(); mesh.connect("a", "b"); mesh.connect("b", "c")
        packet = Packet.create("a", "c", b"hello", now=10)
        self.assertTrue(mesh.send(packet, now=11))
        self.assertEqual(mesh.delivered["c"], [b"hello"])
        self.assertFalse(mesh.send(packet, now=11))
        self.assertEqual(mesh.delivered["c"], [b"hello"])

    def test_partition_and_recovery_route(self):
        mesh = Mesh(); mesh.connect("a", "b"); mesh.connect("b", "c")
        mesh.disconnect("b", "c")
        self.assertIsNone(mesh.route("a", "c"))
        packet = Packet.create("a", "c", b"queued", now=10)
        self.assertFalse(mesh.send(packet, now=11))
        mesh.connect("b", "c")
        self.assertEqual(mesh.route("a", "c"), ["a", "b", "c"])
        self.assertTrue(mesh.send(packet, now=11))

    def test_expiry_size_and_hop_validation(self):
        with self.assertRaises(ValueError): Packet.create("a", "b", b"x", ttl=1, now=10).validate(now=11)
        with self.assertRaises(ValueError): Packet.create("a", "b", b"x", hop_limit=33, now=10)

    def test_integrity_detects_tampering(self):
        key = b"k" * 32; mac = tag(key, b"data")
        self.assertTrue(verify(key, b"data", mac))
        self.assertFalse(verify(key, b"changed", mac))
        with self.assertRaises(ValueError): tag(b"short", b"data")

    def test_sqlite_queue_duplicate_expiry_quota_and_ack(self):
        with tempfile.TemporaryDirectory() as directory:
            store = MessageStore(Path(directory) / "queue.db", max_bytes=5)
            self.assertTrue(store.enqueue("m1", "dst", b"abc", 100, now=1))
            self.assertFalse(store.enqueue("m1", "dst", b"abc", 100, now=1))
            self.assertFalse(store.enqueue("m2", "dst", b"def", 100, now=1))
            self.assertEqual(store.pending("dst", now=2)[0][1], b"abc")
            self.assertTrue(store.acknowledge("m1"))
            self.assertEqual(store.pending("dst", now=2), [])
            self.assertTrue(store.enqueue("expired", "dst", b"x", 2, now=1))
            self.assertEqual(store.pending("dst", now=2), [])

    def test_gateway_authorization_health_and_lease(self):
        registry = GatewayRegistry()
        registry.advertise("g1", authorized=False, healthy=True, lease_until=10)
        registry.advertise("g2", authorized=True, healthy=False, lease_until=10)
        registry.advertise("g3", authorized=True, healthy=True, lease_until=2)
        registry.advertise("g4", authorized=True, healthy=True, lease_until=10)
        self.assertEqual(registry.available(now=3), ["g4"])

    def test_simulation_is_reproducible_and_bounded(self):
        self.assertEqual(simulate(30, seed=42), simulate(30, seed=42))
        self.assertGreaterEqual(simulate(10)["delivery_probability"], 0)


if __name__ == "__main__": unittest.main()
