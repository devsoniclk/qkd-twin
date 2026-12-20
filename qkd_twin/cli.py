from __future__ import annotations
import argparse, json, sys
from . import __version__
from .network import Net


def fmt(bps) -> str:
    for u, f in (("Mbps", 1e6), ("kbps", 1e3)):
        if bps >= f:
            return f"{bps / f:.1f} {u}"
    return f"{bps:.0f} bps"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="qkd-twin", description="Plan a trusted-node QKD network: rates, bottlenecks, relays.")
    ap.add_argument("network", help="JSON with nodes, spans, demands and optional link parameters")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)
    d = json.load(open(a.network))
    p = Net.from_dict(d).plan(d.get("demands", []))
    if a.format == "json":
        print(json.dumps(p, indent=2, default=str)); return 0 if all(r["ok"] for r in p["demands"]) else 1
    print(f"Longest span with any key: {p['max_span_km']:.0f} km (decoy BB84 upper bound)\n\nSPANS")
    for s in sorted(p["spans"], key=lambda s: -s["utilisation"]):
        flag = "  OVERLOADED" if s["rate_bps"] and s["utilisation"] > 1 else ""
        load = "no key" if not s["rate_bps"] else f"load {s['utilisation']:6.1%}"
        print(f"  {s['span']:28} {s['km']:6.1f} km  {fmt(s['rate_bps']):>11}  {load}{flag}")
    print("\nDEMANDS")
    for r in p["demands"]:
        path = " > ".join(r["path"]) or "NO TRUSTED PATH"
        print(f"  {'OK ' if r['ok'] else 'NO '} {r['a']} to {r['b']} needs {fmt(r['need_bps'])}: {path}")
    for x in p["relays_needed"]:
        print(f"\nAdd {x['extra_trusted_nodes']} trusted node(s) on span {x['span']}")
    return 0 if all(r["ok"] for r in p["demands"]) else 1


if __name__ == "__main__":
    sys.exit(main())
