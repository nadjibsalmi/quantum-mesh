import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from unittest.mock import patch

from quantum_mesh.cli import main
from quantum_mesh.simulation import Link, LinkChange, Message, simulate_events, summarize


class EventSimulationTests(unittest.TestCase):
    def test_summary_uses_deliveries_and_elapsed_time(self):
        messages = [Message("a", "b", 10), Message("a", "b", 10)]
        result = simulate_events([Link("a", "b", latency=1, bytes_per_second=10)], messages)
        summary = summarize(messages, result)
        self.assertEqual(summary["delivery_ratio"], 1)
        self.assertEqual(summary["mean_latency"], 2.5)
        self.assertEqual(summary["p95_latency"], 3)
        self.assertAlmostEqual(summary["goodput_bytes_per_second"], 20 / 3)

    def test_scheduled_failure_and_reconnection(self):
        links = [Link("a", "b"), Link("b", "c"), Link("a", "d"), Link("d", "c")]
        changes = [LinkChange("a", "b", 1, False), LinkChange("a", "d", 2, False),
                   LinkChange("a", "b", 3, True)]
        messages = [Message("a", "c", 10, at=t) for t in (0, 1, 2, 3)]
        result = simulate_events(links, messages, changes=changes)
        self.assertEqual([item.delivered for item in result.outcomes], [True, True, False, True])
        self.assertEqual(result.outcomes[2].reason, "no_route")

    def test_unknown_link_change_is_rejected(self):
        with self.assertRaises(ValueError):
            simulate_events([], [], changes=[LinkChange("a", "b", 0, False)])
        with self.assertRaises(ValueError):
            LinkChange("a", "b", float("nan"), False)

    def test_cli_events(self):
        output = StringIO()
        with patch("sys.argv", ["quantum-mesh", "events", "--nodes", "3", "--messages", "2",
                                "--details"]), redirect_stdout(output):
            main()
        result = json.loads(output.getvalue())
        self.assertEqual(result["delivered"], 2)
        self.assertEqual([item["hops"] for item in result["outcomes"]], [2, 2])

    def test_cli_rejects_invalid_values(self):
        with patch("sys.argv", ["quantum-mesh", "simulate", "--nodes", "1"]), \
                redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
            main()
        self.assertEqual(error.exception.code, 2)

    def test_hop_limit_and_route_ties(self):
        from quantum_mesh.simulation import MAX_HOPS

        with self.assertRaises(ValueError):
            Message("a", "b", 1, hop_limit=MAX_HOPS + 1)
        links = [Link("a", "c"), Link("c", "d"), Link("a", "b"), Link("b", "d")]
        result = simulate_events(links, [Message("a", "d", 10)])
        self.assertEqual(result.outcomes[0].hops, 2)
        self.assertTrue(result.outcomes[0].delivered)

    def test_strict_numeric_inputs(self):
        for value in (float("nan"), float("inf"), True, "x"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    Message("a", "b", value)
                with self.assertRaises(ValueError):
                    Link("a", "b", mtu=value)
                with self.assertRaises(ValueError):
                    Link("a", "b", latency=value)
                with self.assertRaises(ValueError):
                    Link("a", "b", bytes_per_second=value)

    def test_outcomes_follow_input_order(self):
        links = [Link("a", "b", latency=1, bytes_per_second=1)]
        result = simulate_events(links, [Message("a", "b", 10), Message("a", "b", 1)])
        self.assertEqual([item.index for item in result.outcomes], [0, 1])
        self.assertEqual([item.latency for item in result.outcomes], [11, 12])
        self.assertTrue(all(item.delivered for item in result.outcomes))

    def test_outcome_for_dropped_message(self):
        result = simulate_events([], [Message("a", "b", 1)])
        self.assertEqual(result.outcomes[0].reason, "no_route")
        self.assertIsNone(result.outcomes[0].latency)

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
