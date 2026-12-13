# Hybrid release-signing design and runbook

## Design

Sign a canonical release manifest, not each artifact separately.
The manifest is the single object operators verify; artifacts are
bound by SHA-256 digest inside it. The drill in `scripts/drill.py`
implements exactly this shape and exercises it with real signatures
(`outputs/drill.log`).

Manifest fields (canonical JSON, sorted keys, no whitespace —
the drill's `canonical()`):

- `format`: `hybrid-release-manifest/1`
- `sequence`: monotonically increasing integer, never reused
- `version`: human version string (e.g. `1.0.9`)
- `previous_manifest_sha256`: hash chain to the prior manifest
- `artifacts[]`: name + full SHA-256 of each image/binary digest
- `key_id`: identifier of the signing key set
- `not_after_sequence`: expiry bound for this manifest

Hybrid signature set — all three must verify (AND-composition, so
breaking any one scheme does not forge a release):

| Component | Role | pk | sig | sign median | verify median |
|---|---|---:|---:|---|---|
| Ed25519 | classical continuity, existing tooling | 32 | 64 | not measured here | not measured here |
| ML-DSA-65 (FIPS 204) | primary PQ, fast | 1,952 | 3,309 | 148.3 µs | 64.6 µs |
| SLH-DSA-SHAKE-128s (FIPS 205) | hash-based diversity, tiny key | 32 | 7,856 | 1154.57 ms | 1424.6 µs |

Total signature material per manifest: 64 + 3,309 + 7,856 =
11,229 bytes. That is large for update metadata but irrelevant at
release cadence: one manifest per release, verified once per
upgrade. ML-DSA-87 (sig 4,627) is the drop-in upgrade if a higher
security category is wanted; SLH-DSA `f` variants trade ~2x
signature size for ~20-30x faster signing and are unnecessary
when signing is a once-per-release offline operation — the `s`
variant's ~1.2 s sign time (measured) is not a constraint.
Context strings: sign with a domain-separation context
(`postfiatd-release-manifest/1`) where the API supports it, so a
release signature can never be replayed as another protocol
signature. (The drill signs the raw canonical bytes; adding the
context string is an integration step, labelled as such.)

Key hierarchy, mirroring the existing VL pattern
(`scripts/generate_vl.py:12-14`): an offline root key set signs a
key manifest binding `key_id` to the three public keys and a
valid sequence range; per-release signing uses the bound key set.
Root public keys are pinned in operator documentation and in the
node image at build time, so verification needs no network trust.

## Verification procedure (operator)

1. Fetch manifest + three signatures; check `key_id` is not on the
   revocation list and is bound by a valid root-signed key manifest.
2. Verify all three signatures over the canonical manifest bytes.
3. Check `sequence` > installed sequence (rollback rule) and
   `sequence` <= `not_after_sequence`; check the hash chain
   against the previously accepted manifest.
4. Pull artifacts by digest; check each SHA-256 against the
   manifest before starting the new version.
Any failure: stop, keep the running version, report. Never fall
back to a rolling tag.

## Rollback runbook

- Intended rollback is a new manifest: higher `sequence`, older
  `version`, `previous_manifest_sha256` chaining to the current
  manifest, signed by the current key set. The monotonic-sequence
  rule then permits it while still rejecting replayed old
  manifests (drill: offered sequence 6 vs installed 7 rejected
  even though its signatures verify — `rollback_rejected: OK`).
- Emergency rollback before a new manifest can be signed: pin the
  previous versioned image digest manually, record the exception,
  and publish the compensating manifest within one release cycle.
  This is a deliberate, logged bypass — not a silent tag re-point.

## Key-compromise runbook

1. Declare compromise; freeze releases from the suspect `key_id`.
2. Publish a root-signed revocation entry naming the `key_id` and
   the first suspect sequence. Verifiers reject that key set from
   that sequence onward (drill: `revoked_key_rejected: OK`).
3. Generate a fresh hybrid key set offline; root signs a new key
   manifest binding it (drill rotation to key set B:
   `rotation_accepted: OK`).
4. Re-issue the current release as a new manifest (higher
   sequence, hash-chained) signed by the new key set, after
   re-verifying artifact digests against a clean rebuild.
5. Operators upgrade by the normal verification procedure; anyone
   who installed a manifest from the revoked key after the suspect
   sequence reinstalls from the re-issued manifest.
6. Post-incident: rotate registry/CI credentials as well — until
   signing is deployed, those credentials are the release trust
   root (see findings), and after deployment they remain the
   distribution channel.

## What is NOT claimed

liboqs is a candidate library, not a production endorsement —
upstream does not recommend it for production use. Production
signing should use a maintained, audited FIPS 204/205
implementation or HSM-backed keys; the sizes and relative costs
measured here transfer, exact timings do not. Constant-time
behaviour, side-channel resistance, and HSM support are
UNMEASURED in this pack.
