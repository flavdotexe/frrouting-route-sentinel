import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from src import collector


class CollectorTests(unittest.TestCase):
    def report(self, routes):
        output = io.StringIO()
        with redirect_stdout(output):
            collector.print_report(routes)
        return output.getvalue()

    def test_empty_table(self):
        routes = collector.parse_routes("{}")

        self.assertEqual(routes, [])
        report = self.report(routes)
        self.assertIn("Unique prefixes: 0", report)
        self.assertIn("The routing table is empty.", report)

    def test_local_and_connected_share_one_prefix(self):
        hop = {"directlyConnected": True, "interfaceName": "lo"}
        routes = collector.parse_routes(json.dumps({
            "10.255.0.1/32": [
                {"protocol": "local", "installed": True, "nexthops": [hop]},
                {
                    "protocol": "connected",
                    "selected": True,
                    "installed": True,
                    "nexthops": [hop],
                },
            ],
        }))

        self.assertFalse(routes[0]["selected"])
        self.assertTrue(routes[1]["selected"])
        report = self.report(routes)
        self.assertIn("Unique prefixes: 1", report)
        self.assertIn("Route entries: 2", report)
        self.assertIn("Selected entries: 1", report)
        self.assertIn("Installed entries (FRR): 2", report)
        self.assertIn("local: 1", report)
        self.assertIn("connected: 1", report)
        self.assertEqual(report.count("directly connected (IP: -, Interface: lo"), 2)

    def test_blackhole_takes_priority_over_unreachable(self):
        hop = {"blackhole": True, "unreachable": True, "fib": True, "weight": 1}
        routes = collector.parse_routes(json.dumps({
            "10.100.0.0/24": [{"protocol": "static", "nexthops": [hop]}],
        }))

        self.assertEqual(routes[0]["nexthops"], [hop])
        self.assertIn("blackhole (IP: -, Interface: -, Weight: 1, Active: -, FIB: yes)",
                      self.report(routes))

    def test_multiple_nexthops_preserve_data_and_order(self):
        nexthops = [
            {
                "ip": "192.0.2.1", "interfaceName": "eth0", "weight": 3,
                "active": True, "fib": False, "interfaceIndex": 2,
            },
            {"ip": "192.0.2.2", "interfaceName": "eth1", "weight": 1, "fib": True},
            {"unreachable": True, "active": False},
        ]
        routes = collector.parse_routes(json.dumps({
            "198.51.100.0/24": [{"nexthops": nexthops}],
        }))

        self.assertEqual(routes[0]["nexthops"], nexthops)
        report = self.report(routes)
        self.assertIn(
            "1. conventional (IP: 192.0.2.1, Interface: eth0, Weight: 3, Active: yes, FIB: no)",
            report,
        )
        self.assertIn("2. conventional (IP: 192.0.2.2, Interface: eth1", report)
        self.assertIn("3. unreachable (IP: -, Interface: -, Weight: -, Active: no", report)

    def test_missing_or_empty_nexthops(self):
        routes = collector.parse_routes('{"192.0.2.0/24": [{}, {"nexthops": []}]}')

        self.assertEqual([route["nexthops"] for route in routes], [[], []])
        self.assertEqual(self.report(routes).count("Nexthops: -"), 2)

    def test_rejects_invalid_nexthops(self):
        for invalid in (None, False, 0, "", {}, [None], [False], [{}, 1]):
            with self.subTest(nexthops=invalid):
                output = json.dumps({"192.0.2.0/24": [{"nexthops": invalid}]})
                with self.assertRaisesRegex(ValueError, "192[.]0[.]2[.]0/24"):
                    collector.parse_routes(output)

    def test_invalid_json_returns_failure(self):
        with self.assertRaises(json.JSONDecodeError):
            collector.parse_routes("{")

        stderr = io.StringIO()
        with patch.object(collector, "collect_route_json", return_value="{"):
            with redirect_stderr(stderr):
                self.assertEqual(collector.main(), 1)
        self.assertIn("Invalid FRR JSON", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
