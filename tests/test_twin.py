import io, json, os, unittest
from contextlib import redirect_stdout
from qkd_twin.cli import main
from qkd_twin.network import Net

EX = os.path.join(os.path.dirname(__file__), "..", "examples", "metro.json")


class T(unittest.TestCase):
    def setUp(self):
        self.d = json.load(open(EX)); self.net = Net.from_dict(self.d)

    def test_rate_falls_with_distance(self):
        self.assertGreater(self.net.rate(5), self.net.rate(50) > 0)
        self.assertEqual(self.net.rate(400), 0)

    def test_routing_via_trusted(self):
        cap, path = self.net.widest_path("bank-hq", "ministry")
        self.assertEqual(path, ["bank-hq", "relay-central", "relay-north", "ministry"])
        self.assertAlmostEqual(cap, self.net.rate(35))

    def test_untrusted_cannot_relay(self):
        d = {"nodes": [{"name": "a"}, {"name": "b"}, {"name": "c"}], "spans": [{"a": "a", "b": "b", "km": 5}, {"a": "b", "b": "c", "km": 5}]}
        self.assertEqual(Net.from_dict(d).widest_path("a", "c"), (0.0, []))

    def test_plan(self):
        p = self.net.plan(self.d["demands"])
        ok = {(r["a"], r["b"]): r["ok"] for r in p["demands"]}
        self.assertTrue(ok[("bank-hq", "datacentre")])
        self.assertFalse(ok[("port-office", "bank-hq")])
        self.assertEqual([x["span"] for x in p["relays_needed"]], ["port-office-relay-north"])

    def test_cli(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main([EX]), 1)


if __name__ == "__main__":
    unittest.main()
