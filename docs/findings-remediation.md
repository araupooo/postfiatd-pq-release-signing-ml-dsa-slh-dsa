# Findings and remediation

Severity is judged for release-artifact trust: can an operator
verify that the bytes they run are the bytes that were released,
and can an attacker substitute or downgrade them?

## F1 — HIGH: no release-artifact signing; registry account is the trust root
Evidence: artifact-signing execution terms 0 hits, checksum
manifest 0 hits (`outputs/inventory.log`); push path
`.github/workflows/build.yml:81-92` ends at `docker push`.
Remediation: hybrid-signed release manifest
(`docs/hybrid-design-runbook.md`); verify by digest before start.
Until then, treat Docker Hub and CI credentials as release keys:
hardware-backed MFA, least-privilege tokens, audit log review.

## F2 — HIGH: mutable rolling tags are the default deploy target
Evidence: `docs/RELEASE.md:37` (rolling tag overwritten every
build), `.github/workflows/deploy.yml:159` defaults to
`-light-latest`. A compromised or mistaken push silently changes
what "latest" means for every operator who pulls.
Remediation: default deploys to versioned tags pinned by digest;
keep rolling tags for development only.

## F3 — HIGH: rollback has no cryptographic floor
Evidence: `docs/RELEASE.md:79-87` rollback = run update with an
older version; no sequence check anywhere in the update path
(`.github/workflows/update.yml:96-107`). Downgrade to a known-vulnerable
version is indistinguishable from intended rollback.
Remediation: monotonic manifest sequence + signed rollback
manifests (runbook); drill demonstrates rejection.

## F4 — MEDIUM: versioned-tag immutability is registry policy, not proof
Evidence: overwrite check `.github/workflows/build.yml:56-69`
queries Docker Hub existence; `docs/RELEASE.md:87` calls the tag
immutable. Deletion + re-push by an account holder defeats it and
leaves no operator-visible evidence.
Remediation: signed manifest records the digest; tag mutability
then cannot change accepted bytes.

## F5 — MEDIUM: no PQ migration surface exists yet
Evidence: ML-DSA terms 0 hits, SLH-DSA terms 0 hits; protocol keys
are secp256k1/Ed25519 (`include/xrpl/protocol/KeyType.h:28`).
There is no release key or manifest format to migrate, so the
choice is greenfield — an advantage if taken before mainnet
release volume grows, a liability if deferred until a classical
break forces it under time pressure.
Remediation: adopt the hybrid now at release cadence, where PQ
signature size (11,229 bytes total) and SLH-DSA sign time
(~1.2 s measured) are non-constraints.

## F6 — MEDIUM: candidate-library caveat
liboqs upstream does not recommend itself for production use.
Measured sizes match FIPS 204/205 parameter sets and relative
costs are informative, but production signing needs an audited
implementation and protected key storage. UNMEASURED here:
constant-time behaviour, fault resistance, HSM/PKCS#11 support,
Ed25519 timings (not benchmarked in this pack).

## F7 — LOW: base image tag-pinned, not digest-pinned
Evidence: `Dockerfile:17` `FROM ubuntu:24.04`. Rebuilds are not
byte-reproducible against a moving base tag, which weakens any
future digest comparison.
Remediation: pin base by digest; record it in the release manifest.
