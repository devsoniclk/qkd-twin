# qkd-twin

**Plan a city quantum key distribution network before you lay fibre.**

Describe your sites, trusted relay nodes, fibre spans and how much key each pair of sites needs. `qkd-twin` computes each span's secret key rate, routes every demand through trusted nodes along the widest path, shows which spans are overloaded and tells you where extra relays are needed.

```bash
pip install git+https://github.com/devsoniclk/qkd-twin
qkd-twin examples/metro.json
```

```
SPANS
  port-office-relay-north       240.0 km        0 bps  no key
  datacentre-relay-central       18.0 km     5.6 Mbps  load   1.2%
DEMANDS
  OK  bank-hq to ministry needs 10.0 kbps: bank-hq > relay-central > relay-north > ministry
  NO  port-office to bank-hq needs 1.0 kbps: NO TRUSTED PATH
Add 1 trusted node(s) on span port-office-relay-north
```

Span rates use the asymptotic decoy-state BB84 model from [qkd-link](https://github.com/devsoniclk/qkd-link) (Lo, Ma and Chen 2005). That is an upper bound: real links deliver less after finite-key and device effects. Untrusted nodes never relay keys. The example city is fictional. MIT licensed, no dependencies.
