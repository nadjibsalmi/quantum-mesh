import unittest

from quantum_mesh.simulation import Link, Message, simulate_events


class EventSimulationTests(unittest.TestCase):
    def test_multihop_serialization_and_latency(self):
        links = [Link("a", "b", 0.1, 100), Link("b", "c", 0.2, 100)]
        result = simulate_events(links, [Message("a", "c", 10)])
        self.assertEqual((result.sent, result.delivered, result.hops), (1, 1, 2))
        self.assertAlmostEqual(result.latencies[0], 0.5)
        self.assertEqual(result.transmitted_bytes, 20)

    def test_queue_and_loss(self):
        result = simulate_events(
            [Link("a", "b", bytes_per_second=10, capacity=1, loss=1)],
            [Message("a", "b", 10), Message("a", "b", 10)],
        )
        self.assertEqual(result.dropped, {"loss": 1, "queue_full": 1})
        self.assertEqual(result.delivered, 0)

    def test_hop_limit_mtu_and_unreachable(self):
        links = [Link("a", "b", mtu=10), Link("b", "c")]
        messages = [Message("a", "c", 1, hop_limit=1), Message("a", "b", 11),
                    Message("c", "a", 1)]
        self.assertEqual(simulate_events(links, messages).dropped,
                         {"mtu": 1, "no_route": 1, "hop_limit": 1})

    def test_seed_is_local_and_repeatable(self):
        links = [Link("a", "b", loss=0.4)]
        messages = [Message("a", "b", 10, at=i) for i in range(50)]
        self.assertEqual(simulate_events(links, messages, seed=9),
                         simulate_events(links, messages, seed=9))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            Link("a", "b", latency=float("nan"))
        with self.assertRaises(ValueError):
            Message("a", "a", 1)
        with self.assertRaises(ValueError):
            simulate_events([Link("a", "b"), Link("a", "b")], [])
