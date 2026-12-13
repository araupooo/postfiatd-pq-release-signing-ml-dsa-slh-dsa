# Fresh-copy reproduction transcript

Performed 2026-12-13 on x86_64 Linux, from a fresh copy of this
pack in a clean directory (equivalent to a fresh clone for the
committed files), against the pinned postfiatd checkout
`0085a1ff885d6a446369cf73a4430f75af22be55` and a local liboqs
0.16.0 build (commit `5a1a854b0dc9f2141bdc771c555ee60c37950183`).
CI performs the same steps on a clean runner, building pinned
liboqs from source (`.github/workflows/ci.yml`).

```sh
python3 scripts/verify_digests.py
# digests_ok: 18 digests_bad: 0
# DIGESTS: OK

python3 scripts/inventory.py <pinned-postfiatd-checkout> > /tmp/inv.log
diff outputs/inventory.log /tmp/inv.log
# (no differences — byte-identical)
# INVENTORY_BYTE_IDENTICAL

python3 scripts/run_benchmarks.py 50 bench   # smoke, scale 50
# smoke_exit: 0
# 15 x round_trip: OK
# sizes_bytes: public_key=1952 secret_key=4032 signature=3309
# sizes_bytes: public_key=64 secret_key=128 signature=49856
# ALL_CHECKS: OK

python3 scripts/run_benchmarks.py 1 drill
# drill_exit: 0
# tamper_rejected: OK
# rollback_rejected: OK
# revoked_key_rejected: OK
# rotation_accepted: OK
# DRILL: OK

python3 scripts/run_benchmarks.py 50 bench   # without liboqs build
# unmeasured_exit: 2
# UNMEASURED: liboqs static library not found ...
```

Deterministic outputs (inventory, sizes, verdicts) reproduce
byte-identically / verdict-identically. Timings are
machine-specific; the committed full runs
(`outputs/benchmark.log`, `outputs/benchmark-run2.log`) are the
reference distributions for the measuring machine.
