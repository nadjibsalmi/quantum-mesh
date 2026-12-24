import math
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from quantum_mesh.network import GatewayRegistry, Mesh, simulate
from quantum_mesh.protocol import Packet
from quantum_mesh.security import PeerAuthenticator, tag, verify
from quantum_mesh.storage import MessageStore


class CoreTests(unittest.TestCase):
    def test_five_node_authenticated_multihop_delivery(self):
        authenticator = PeerAuthenticator()
        authenticator.register("n0", b"0" * 32)
        mesh = Mesh(authenticator=authenticator)
        for index in range(4):
            mesh.connect(f"n{index}", f"n{index + 1}")
        packet = Packet.create("n0", "n4", b"five-node", now=10)
        signed = authenticator.sign_packet(packet)

        self.assertTrue(mesh.send(signed, now=11))
        self.assertEqual(mesh.delivered["n4"], [b"five-node"])

    def test_multihop_route_and_duplicate_suppression(self):
        mesh = Mesh()
        mesh.connect("a", "b")
        mesh.connect("b", "c")
        packet = Packet.create("a", "c", b"hello", now=10)

        self.assertTrue(mesh.send(packet, now=11))
        self.assertEqual(mesh.delivered["c"], [b"hello"])
        self.assertFalse(mesh.send(packet, now=11))
        self.assertEqual(mesh.delivered["c"], [b"hello"])

    def test_partition_recovery_and_delayed_delivery_survive_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "queue.sqlite3"
            first_store = MessageStore(path)
            authenticator = PeerAuthenticator()
            authenticator.register("a", b"a" * 32)
            mesh = Mesh(authenticator=authenticator)
            mesh.connect("a", "b")
            mesh.connect("b", "c")
            mesh.disconnect("b", "c")
            unsigned = Packet.create("a", "c", b"deferred", now=10, packet_id="m1")
            packet = authenticator.sign_packet(unsigned)

            self.assertEqual(mesh.send_or_store(packet, first_store, now=11), "queued")
            self.assertEqual(first_store.pending("c", now=12)[0][1], b"deferred")

            recovered_store = MessageStore(path)
            restored = recovered_store.pending_packets("c", now=13)
            self.assertEqual(len(restored), 1)
            self.assertTrue(authenticator.verify_packet(restored[0]))
            mesh.connect("b", "c")
            self.assertEqual(mesh.flush_pending("c", recovered_store, now=13), 1)
            self.assertEqual(mesh.delivered["c"], [b"deferred"])
            self.assertEqual(recovered_store.pending("c", now=13), [])

    def test_authenticated_peer_proof_and_invalid_packet_rejected(self):
        authenticator = PeerAuthenticator()
        authenticator.register("alice", b"k" * 32)
        challenge = authenticator.challenge()
        proof = authenticator.prove_challenge("alice", challenge)
        self.assertTrue(authenticator.verify_challenge("alice", challenge, proof))
        self.assertFalse(authenticator.verify_challenge("alice", challenge, b"bad"))
        replay_challenge = authenticator.challenge()
        replay_proof = authenticator.prove_challenge("alice", replay_challenge)
        self.assertTrue(authenticator.verify_challenge("alice", replay_challenge,
                                                       replay_proof))
        self.assertFalse(authenticator.verify_challenge("alice", replay_challenge,
                                                        replay_proof))

        mesh = Mesh(authenticator=authenticator)
        mesh.connect("alice", "bob")
        unsigned = Packet.create("alice", "bob", b"payload", now=10)
        self.assertEqual(mesh.send_or_store(unsigned, MessageStore(":memory:"), now=11),
                         "rejected")
        signed = authenticator.sign_packet(unsigned)
        self.assertTrue(mesh.send(signed, now=11))
        tampered = replace(signed, payload=b"forged")
        self.assertFalse(mesh.send(tampered, now=11))

    def test_expiry_limits_and_non_finite_timestamp_validation(self):
        with self.assertRaises(ValueError):
            Packet.create("a", "b", b"x", ttl=1, now=10).validate(now=11)
        with self.assertRaises(ValueError):
            Packet.create("a", "b", b"x", hop_limit=33, now=10)
        with self.assertRaises(ValueError):
            Packet.create("a", "b", b"x", ttl=math.inf, now=10)
        with self.assertRaises(ValueError):
            Packet.create("a", "b", b"x", ttl=31 * 24 * 60 * 60, now=10)

    def test_integrity_helper_detects_tampering(self):
        key = b"k" * 32
        mac = tag(key, b"data")
        self.assertTrue(verify(key, b"data", mac))
        self.assertFalse(verify(key, b"changed", mac))
        with self.assertRaises(ValueError):
            tag(b"short", b"data")

    def test_sqlite_queue_duplicate_expiry_quota_ack_and_packet_metadata(self):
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

            packet = Packet.create("src", "dst", b"abc", now=1, packet_id="m3")
            self.assertTrue(store.enqueue_packet(packet, now=2))
            restored = store.pending_packets("dst", now=3)
            self.assertEqual(restored, [packet])

            count_limited = MessageStore(Path(directory) / "count.db", max_messages=1)
            self.assertTrue(count_limited.enqueue("zero-1", "dst", b"", 100, now=1))
            self.assertFalse(count_limited.enqueue("zero-2", "dst", b"", 100, now=1))

    def test_in_memory_store_persists_across_connections(self):
        store = MessageStore(":memory:")
        self.assertTrue(store.enqueue("memory-1", "dst", b"kept", 100, now=1))
        self.assertEqual(store.pending("dst", now=2), [("memory-1", b"kept", 100.0)])
        store.close()

    def test_gateway_failover_uses_authorized_reachable_gateway(self):
        registry = GatewayRegistry()
        registry.advertise("g1", authorized=True, healthy=True, lease_until=100)
        registry.advertise("g2", authorized=False, healthy=True, lease_until=100)
        registry.advertise("g3", authorized=True, healthy=True, lease_until=2)
        mesh = Mesh()
        mesh.connect("source", "relay")
        mesh.connect("relay", "g1")
        mesh.connect("source", "g4")
        registry.advertise("g4", authorized=True, healthy=True, lease_until=100)

        self.assertEqual(registry.available(now=3), ["g1", "g4"])
        self.assertEqual(registry.select(mesh, "source", now=3), "g4")
        mesh.disconnect("source", "g4")
        self.assertEqual(registry.select(mesh, "source", now=3), "g1")

    def test_simulation_is_reproducible_and_bounded(self):
        self.assertEqual(simulate(30, seed=42), simulate(30, seed=42))
        self.assertGreaterEqual(simulate(10)["delivery_probability"], 0)


if __name__ == "__main__":
    unittest.main()
