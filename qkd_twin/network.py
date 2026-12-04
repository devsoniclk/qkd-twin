"""Trusted-node QKD network model.

Nodes are endpoints or trusted relays. Each fibre span is a point-to-point QKD
link whose secret key rate comes from the decoy-state BB84 model in rate.py.
Keys between distant sites are relayed hop by hop through trusted nodes, so an
end-to-end path delivers at most the rate of its slowest span, and spans are
shared by every demand routed over them."""
from __future__ import annotations
import heapq, math
from dataclasses import dataclass, field, replace
from typing import Dict, List, Optional, Tuple
from .rate import Link, max_distance, optimise_mu


@dataclass
class Net:
    nodes: Dict[str, Dict]                     # name -> {"trusted": bool}
    spans: Dict[Tuple[str, str], float]        # (a, b) sorted -> km
    link: Link = field(default_factory=Link)
    _cache: Dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, d: Dict) -> "Net":
        nodes = {n["name"]: {"trusted": bool(n.get("trusted", False))} for n in d["nodes"]}
        spans = {}
        for s in d["spans"]:
            a, b = s["a"], s["b"]
            if a not in nodes or b not in nodes:
                raise ValueError(f"span {a}-{b} references an unknown node")
            spans[tuple(sorted((a, b)))] = float(s["km"])
        link = replace(Link(), **d.get("link", {}))
        return cls(nodes, spans, link)

    def rate(self, km: float) -> float:
        if km not in self._cache:
            self._cache[km] = optimise_mu(self.link, km)[1] * self.link.rep_rate_hz
        return self._cache[km]

    def neighbours(self, n: str):
        for (a, b), km in self.spans.items():
            if a == n:
                yield b, km
            elif b == n:
                yield a, km

    def widest_path(self, src: str, dst: str) -> Tuple[float, List[str]]:
        """Path maximising the bottleneck span rate; only trusted nodes may relay."""
        best = {src: math.inf}
        prev: Dict[str, Optional[str]] = {src: None}
        pq = [(-math.inf, src)]
        while pq:
            w, n = heapq.heappop(pq)
            w = -w
            if n == dst:
                break
            if w < best.get(n, 0):
                continue
            if n != src and not self.nodes[n]["trusted"]:
                continue
            for m, km in self.neighbours(n):
                cap = min(w, self.rate(km))
                if cap > best.get(m, 0):
                    best[m], prev[m] = cap, n
                    heapq.heappush(pq, (-cap, m))
        if dst not in prev:
            return 0.0, []
        path, n = [], dst
        while n is not None:
            path.append(n); n = prev[n]
        return best[dst], path[::-1]

    def plan(self, demands: List[Dict]) -> Dict:
        load: Dict[Tuple[str, str], float] = {k: 0.0 for k in self.spans}
        rows = []
        for d in demands:
            cap, path = self.widest_path(d["a"], d["b"])
            for x, y in zip(path, path[1:]):
                load[tuple(sorted((x, y)))] += d["bps"]
            rows.append({"a": d["a"], "b": d["b"], "need_bps": d["bps"], "path": path, "bottleneck_bps": cap})
        spans = []
        for k, km in self.spans.items():
            r = self.rate(km)
            spans.append({"span": f"{k[0]}-{k[1]}", "km": km, "rate_bps": r, "load_bps": load[k],
                          "utilisation": (load[k] / r) if r else math.inf})
        dmax = max_distance(self.link)
        for row in rows:
            p = row["path"]
            hops = [spans[[s["span"] for s in spans].index("-".join(sorted((x, y))))] for x, y in zip(p, p[1:])] if p else []
            row["ok"] = bool(p) and all(h["utilisation"] <= 1 for h in hops)
        return {"max_span_km": dmax, "demands": rows, "spans": spans,
                "relays_needed": [{"span": s["span"], "extra_trusted_nodes": math.ceil(s["km"] / dmax) - 1}
                                  for s in spans if s["km"] > dmax]}
