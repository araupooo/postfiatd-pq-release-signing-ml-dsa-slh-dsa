# Source inventory — release, signing, update, rollback, keys

Pinned tree: postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.
Method: `scripts/inventory.py` (read-only text scan, 1,779 files
in the local checkout — including 2 untracked files; a clean
checkout of the same pinned commit scans 1,777 — excluding
`.git/` and `build/`); unedited output in
`outputs/inventory.log`. Every line number below is taken from that
log's anchors or verified against the pinned checkout. Absences are
labelled ABSENT with the measured hit count that establishes them.

## Release path (present)

- Version source of truth: `src/libxrpl/protocol/BuildInfo.cpp:39`
  (`versionString = "1.0.9"`); CI extracts it to tag images
  (`docs/RELEASE.md:5-11`).
- Image build/push: `.github/workflows/build.yml:81`
  (`docker/login-action@v3`), `:87` (`docker/build-push-action@v5`),
  `:92` (`push: true`). No signing step follows the push in that
  workflow — ABSENT (artifact-signing execution terms: 0 hits).
- Overwrite protection: `.github/workflows/build.yml:56` checks
  Docker Hub for an existing versioned tag and fails if present;
  documented at `docs/RELEASE.md:53-63`. This is a registry-side
  existence check, not a cryptographic guarantee: whoever controls
  the registry account can delete and re-push a tag.
- GitHub Release: `.github/workflows/testnet-build.yml:70`
  (`gh release create`), notes generated from merged pull requests
  (`docs/RELEASE.md:24-30`). The release carries no attached
  binaries, checksums, or signatures in the pinned workflow —
  checksum-manifest terms: 0 hits (ABSENT).
- Image tags: rolling `-latest` (mutable, overwritten every build)
  plus versioned tags, `docs/RELEASE.md:32-51`. Deploy defaults to
  the rolling tag: `.github/workflows/deploy.yml:159`
  (`agtipft/postfiatd:${NETWORK:-devnet}-light-latest`).
- Base image: `Dockerfile:17` (`FROM ubuntu:24.04 AS builder`) —
  tag-pinned, not digest-pinned, in the pinned tree.

## Update and rollback (present, unsigned)

- Update: `.github/workflows/update.yml:26` accepts a version
  input; `:96-107` rewrites the compose image tag, then
  `docker compose pull` + `up -d` over SSH as root (`:87-88`).
  No signature or digest verification of the pulled image occurs
  in that path — ABSENT.
- Rollback: `docs/RELEASE.md:79-87` — run the update workflow with
  a previous version; the versioned tag is "immutable and always
  available on Docker Hub". Rollback protection is therefore
  procedural: nothing in the node or the update path rejects an
  older-than-installed version, and nothing distinguishes an
  operator-intended rollback from an attacker-induced downgrade.
- Auto-update in the daemon: ABSENT (0 hits for
  `auto-update|self-update`). Upgrades are operator/CI initiated.

## Signing and keys (present: validator/exclusion only)

- Validator-list (VL) signing: `scripts/generate_vl.py:12-14` —
  Ed25519 master key identifies the publisher, secp256k1 ephemeral
  key signs the VL blob, manifest binds the two. This is the one
  mature key-hierarchy pattern in the tree and the model the
  hybrid release design mirrors.
- Exclusion-list signing: `scripts/sign_exclusion_list.py:59`
  (`sign_message_ed25519`), Ed25519 only.
- Key types in the protocol: `include/xrpl/protocol/KeyType.h:28`
  (`enum class KeyType`); the tree's signature schemes are
  secp256k1 ECDSA and Ed25519 (term hits: secp256k1 12,746,
  ed25519 737 — counts include tests/docs, so they establish
  presence, not proportions).
- Post-quantum signing: ABSENT. ML-DSA terms: 0 hits. SLH-DSA
  terms: 0 hits. No release key, release manifest format, key
  revocation list, or offline signing procedure exists in the
  pinned tree to migrate — this is a greenfield design decision.
- Cosign is mentioned only as a deferred suggestion in a review
  document (`docs/dynamic-unl/reviews/FeedbackAnalysis_Codex54.md:333-341`),
  not executed anywhere; the inventory's execution-pattern count
  is 0. Mention is not deployment.
