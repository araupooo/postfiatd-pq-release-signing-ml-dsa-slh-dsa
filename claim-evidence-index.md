# Claim-evidence index

Labels: [FAKTA] measured or directly sourced, with date;
[ESTIMASI] modelled/reported, never a measured fact;
[ANALISIS] interpretation. Pinned postfiatd commit
`0085a1ff885d6a446369cf73a4430f75af22be55`; liboqs 0.16.0 commit
`5a1a854b0dc9f2141bdc771c555ee60c37950183`; measurements 2026-12-13.

| # | Claim | Label | Evidence |
|---|---|---|---|
| C1 | No ML-DSA/SLH-DSA code in pinned tree | [FAKTA] | `outputs/inventory.log`: ml_dsa_terms_hits 0, slh_dsa_terms_hits 0, pq_release_signing_present NO |
| C2 | No artifact-signing execution, checksum manifest, or auto-update | [FAKTA] | inventory.log: artifact_signing_terms_hits 0, checksum_manifest_terms_hits 0, auto_update_terms_hits 0 |
| C3 | Release = Docker push + GitHub Release, unsigned | [FAKTA] | `.github/workflows/build.yml:81,87,92`; `.github/workflows/testnet-build.yml:70`; anchors in inventory.log |
| C4 | Version source BuildInfo.cpp:39 = 1.0.9 | [FAKTA] | anchor_version_source in inventory.log |
| C5 | Rolling tag mutable, deploy defaults to it | [FAKTA] | `docs/RELEASE.md:37`; `.github/workflows/deploy.yml:159` anchor |
| C6 | Rollback = older version via update workflow, no sequence floor | [FAKTA] | `docs/RELEASE.md:79-87`; `.github/workflows/update.yml:26,98` anchors |
| C7 | VL key hierarchy Ed25519 master + secp256k1 ephemeral exists | [FAKTA] | `scripts/generate_vl.py:12-14` anchors |
| C8 | Exclusion signing is Ed25519 | [FAKTA] | `scripts/sign_exclusion_list.py:59` anchor |
| C9 | Sizes for all 15 sets (ML-DSA 3 + SLH-DSA pure 12) | [FAKTA] | `outputs/benchmark.log` sizes_bytes lines; FIPS 204 Table 2, FIPS 205 Table 2 |
| C10 | Timing distributions, medians in README | [FAKTA] | `outputs/benchmark.log` + `benchmark-run2.log`, unedited, n per row |
| C11 | Round-trip + tamper (signature and message) reject, all sets | [FAKTA] | benchmark.log verdict lines, ALL_CHECKS OK |
| C12 | Hybrid drill: verify/tamper/rollback/revoked/rotation | [FAKTA] | `outputs/drill.log`, DRILL OK, full SHA-256 printed |
| C13 | Hybrid total signature material 11,229 bytes | [FAKTA] | arithmetic on C9/C12: 64 + 3,309 + 7,856 |
| C14 | SLH-DSA s sign ~1.2 s is a non-constraint at release cadence | [ANALISIS] | C10 median + release frequency from docs/RELEASE.md |
| C15 | Registry/CI account is current trust root | [ANALISIS] | C2 + C3 + C5 |
| C16 | ML-DSA-65 + SLH-DSA-SHAKE-128s is the right hybrid pair | [ANALISIS] | C9, C10, docs/hybrid-design-runbook.md |
| C17 | Ed25519 sign/verify timings | UNMEASURED | not benchmarked in this pack; no number claimed |
| C18 | Constant-time / side-channel / HSM behaviour | UNMEASURED | out of scope; liboqs production caveat in findings F6 |
| C19 | Pre-hash SLH-DSA variants | UNMEASURED | excluded by design, labelled in README; not FIPS 205 parameter sets |
| C20 | Production readiness of liboqs | [FAKTA] | upstream does not recommend production use (liboqs README, pinned commit) |
