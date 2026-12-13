# Post-quantum release-signing assessment: ML-DSA vs SLH-DSA

Commit-pinned assessment of ML-DSA (FIPS 204) and SLH-DSA (FIPS 205)
for signing postfiatd release artifacts — container images, binaries,
and update metadata — measured 2026-12-13.

## Headline result

The pinned postfiatd tree has **no release-artifact signing at all**:
no ML-DSA or SLH-DSA code, no artifact-signing tooling, no checksum
manifest, and no auto-update path (all four absence verdicts are
measured in `outputs/inventory.log`). Releases are Docker Hub images
pushed by CI plus a GitHub Release with generated notes; rollback is
re-pointing a compose file at an older versioned tag and pulling.
Trust therefore rests on registry/CI account security and mutable
rolling tags, not on signatures an operator can verify offline.
The signature numbers below characterise liboqs 0.16.0, the candidate
library a signing integration would call — not daemon code.

- Pinned source: postfiatd commit
  `0085a1ff885d6a446369cf73a4430f75af22be55`
  (https://github.com/postfiatorg/postfiatd)
- Candidate library: liboqs 0.16.0, commit
  `5a1a854b0dc9f2141bdc771c555ee60c37950183`
  (https://github.com/open-quantum-safe/liboqs)
- Standards: FIPS 204 (ML-DSA), FIPS 205 (SLH-DSA), NIST, 2024-08-13.

## Measured medians (run 1, 2026-12-13, x86_64, machine-specific)

256-byte manifest-shaped message. Sizes in bytes; timings are
medians with sample counts. Full distributions (min, mean, median,
p95, max), round-trip and tamper verdicts for every set are in the
unedited logs under `outputs/`. A second full run is committed as
`outputs/benchmark-run2.log` for drift comparison.

| Parameter set | pk | sk | sig | keypair | sign | verify |
|---|---:|---:|---:|---|---|---|
| ML-DSA-44 | 1312 | 2560 | 2420 | 33.8 µs (n=200) | 96.4 µs (n=500) | 36.7 µs (n=1000) |
| ML-DSA-65 | 1952 | 4032 | 3309 | 59.0 µs (n=200) | 148.3 µs (n=500) | 64.6 µs (n=1000) |
| ML-DSA-87 | 2592 | 4896 | 4627 | 82.8 µs (n=200) | 183.7 µs (n=500) | 83.9 µs (n=1000) |
| SLH_DSA_PURE_SHA2_128S | 32 | 64 | 7856 | 94.21 ms (n=20) | 734.30 ms (n=20) | 725.7 µs (n=50) |
| SLH_DSA_PURE_SHA2_128F | 32 | 64 | 17088 | 1676.3 µs (n=50) | 35.03 ms (n=50) | 2118.8 µs (n=100) |
| SLH_DSA_PURE_SHA2_192S | 48 | 96 | 16224 | 137.97 ms (n=20) | 1342.04 ms (n=20) | 1045.5 µs (n=50) |
| SLH_DSA_PURE_SHA2_192F | 48 | 96 | 35664 | 2138.4 µs (n=50) | 57.23 ms (n=50) | 3114.6 µs (n=100) |
| SLH_DSA_PURE_SHA2_256S | 64 | 128 | 29792 | 92.78 ms (n=20) | 1176.27 ms (n=20) | 1552.1 µs (n=50) |
| SLH_DSA_PURE_SHA2_256F | 64 | 128 | 49856 | 5650.5 µs (n=50) | 118.82 ms (n=50) | 3103.8 µs (n=100) |
| SLH_DSA_PURE_SHAKE_128S | 32 | 64 | 7856 | 151.21 ms (n=20) | 1154.57 ms (n=20) | 1424.6 µs (n=50) |
| SLH_DSA_PURE_SHAKE_128F | 32 | 64 | 17088 | 2279.5 µs (n=50) | 54.46 ms (n=50) | 3092.0 µs (n=100) |
| SLH_DSA_PURE_SHAKE_192S | 48 | 96 | 16224 | 214.20 ms (n=20) | 2011.97 ms (n=20) | 1612.8 µs (n=50) |
| SLH_DSA_PURE_SHAKE_192F | 48 | 96 | 35664 | 3388.3 µs (n=50) | 89.12 ms (n=50) | 4684.5 µs (n=100) |
| SLH_DSA_PURE_SHAKE_256S | 64 | 128 | 29792 | 142.63 ms (n=20) | 1811.42 ms (n=20) | 2460.6 µs (n=50) |
| SLH_DSA_PURE_SHAKE_256F | 64 | 128 | 49856 | 8792.1 µs (n=50) | 182.40 ms (n=50) | 4769.1 µs (n=100) |

Reading: ML-DSA-65 signs in 148.3 µs with a 3,309-byte
signature; SLH-DSA-SHAKE-128s signs in 1154.57 ms — roughly
four orders of magnitude slower — with a 7,856-byte signature but a
32-byte public key. For release signing, where signing happens once
per release and verification once per operator upgrade, both costs
are operationally trivial; the deciding factors are signature size
in update metadata, assumption diversity, and key management, not
speed. The recommended hybrid (Ed25519 + ML-DSA-65 +
SLH-DSA-SHAKE-128s over a hash-chained, sequence-numbered manifest)
is specified in `docs/hybrid-design-runbook.md` and exercised with
real signatures in `outputs/drill.log`: hybrid verify, tamper
rejection, rollback rejection, revoked-key rejection, and rotation
all pass (`DRILL: OK`).

Scope of SLH-DSA coverage: all 12 pure FIPS 205 parameter sets
(SHA2/SHAKE × 128/192/256 × s/f) enabled in the local liboqs build.
The pre-hash SLH-DSA variants liboqs also exposes are not separate
FIPS 205 parameter sets and were not benchmarked; that exclusion is
labelled, not silent.

## Layout

- `docs/source-inventory.md` — pinned inventory, file:line, absences
- `docs/hybrid-design-runbook.md` — hybrid design, rollback and
  key-compromise runbook
- `docs/findings-remediation.md` — severity-ranked findings
- `claim-evidence-index.md` — every claim mapped to evidence
- `scripts/inventory.py` — deterministic inventory (stdlib only)
- `scripts/bench_release_sig.c`, `scripts/bench_common.h` — harness
- `scripts/release_sign.c`, `scripts/drill.py` — hybrid drill
- `scripts/run_benchmarks.py` — compile+run, or honest UNMEASURED
- `scripts/verify_digests.py` — SHA256SUMS verification
- `outputs/` — unedited logs from 2026-12-13
- `fresh-clone-repro.md` — fresh-copy reproduction transcript
- `SHA256SUMS`, `manifest.json` — full SHA-256 manifests;
  `manifest.json` carries `primary_digest`, the SHA-256 of
  `SHA256SUMS`
- `.github/workflows/ci.yml` — clean-runner CI

## Reproduce

```sh
python3 scripts/verify_digests.py
git clone https://github.com/postfiatorg/postfiatd
git -C postfiatd checkout 0085a1ff885d6a446369cf73a4430f75af22be55
python3 scripts/inventory.py postfiatd
git clone --depth 1 --branch 0.16.0 \
  https://github.com/open-quantum-safe/liboqs scripts/vendor/liboqs
cmake -S scripts/vendor/liboqs -B scripts/vendor/liboqs/build \
  -DOQS_MINIMAL_BUILD="SIG_ml_dsa_44;SIG_ml_dsa_65;SIG_ml_dsa_87;SIG_slh_dsa_pure_sha2_128s;SIG_slh_dsa_pure_sha2_128f;SIG_slh_dsa_pure_sha2_192s;SIG_slh_dsa_pure_sha2_192f;SIG_slh_dsa_pure_sha2_256s;SIG_slh_dsa_pure_sha2_256f;SIG_slh_dsa_pure_shake_128s;SIG_slh_dsa_pure_shake_128f;SIG_slh_dsa_pure_shake_192s;SIG_slh_dsa_pure_shake_192f;SIG_slh_dsa_pure_shake_256s;SIG_slh_dsa_pure_shake_256f" \
  -DCMAKE_BUILD_TYPE=Release
cmake --build scripts/vendor/liboqs/build -j4
python3 scripts/run_benchmarks.py 1 bench   # full (minutes: SLH-DSA s sets)
python3 scripts/run_benchmarks.py 1 drill   # hybrid drill
python3 scripts/run_benchmarks.py 50 bench  # smoke
```

Without a liboqs build, `run_benchmarks.py` prints UNMEASURED with
the exact missing dependency and exits 2. It never fabricates
numbers. Deterministic outputs (inventory verdicts/anchors/hit
counts, sizes, verdicts) are byte-identical on rerun, except
`files_scanned`: the bundled log records 1779 from a local
checkout containing 2 untracked files, vs 1777 in a clean
checkout of the same pinned commit, so CI excludes that one
line from its inventory diff. Timings are machine-specific and will
differ — compare structure and verdicts, not exact microseconds.
