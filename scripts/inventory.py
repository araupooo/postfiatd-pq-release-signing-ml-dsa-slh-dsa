#!/usr/bin/env python3
"""Deterministic release/signing/update/rollback/key inventory of a
pinned postfiatd checkout. Read-only text scan; stdlib only.
Usage: inventory.py <checkout-dir>
Prints term-hit counts, curated file:line anchors (first exact hit),
and absence verdicts. Counts exclude .git/ and build/.
SPDX-License-Identifier: MIT
"""
import os, re, subprocess, sys

TERMS = {
    "ml_dsa_terms": r"ML-DSA|ML_DSA|Dilithium",
    "slh_dsa_terms": r"SLH-DSA|SLH_DSA|SPHINCS",
    "artifact_signing_terms": r"cosign sign|sigstore/|minisign -|slsa-github-generator|in-toto-run",
    "checksum_manifest_terms": r"SHA256SUMS|checksums?\.txt",
    "auto_update_terms": r"auto-update|self-update",
    "rollback_terms": r"rollback|roll-back",
    "docker_push_terms": r"docker/build-push-action|docker compose pull",
    "ed25519_terms": r"ed25519",
    "secp256k1_terms": r"secp256k1",
}
ANCHORS = [
    ("version_source", "src/libxrpl/protocol/BuildInfo.cpp", "versionString ="),
    ("key_type_enum", "include/xrpl/protocol/KeyType.h", "enum class KeyType"),
    ("docker_login", ".github/workflows/build.yml", "docker/login-action"),
    ("docker_build_push", ".github/workflows/build.yml", "docker/build-push-action"),
    ("docker_push_true", ".github/workflows/build.yml", "push: true"),
    ("existing_tag_check", ".github/workflows/build.yml",
     "Check for existing versioned tag"),
    ("github_release_create", ".github/workflows/testnet-build.yml",
     "gh release create"),
    ("release_rollback_doc", "docs/RELEASE.md", "## Rollback"),
    ("release_overwrite_doc", "docs/RELEASE.md", "## Overwrite Protection"),
    ("update_version_input", ".github/workflows/update.yml",
     "Image version to deploy"),
    ("update_compose_pull", ".github/workflows/update.yml", "docker compose pull"),
    ("deploy_rolling_image", ".github/workflows/deploy.yml", "-light-latest"),
    ("vl_master_key", "scripts/generate_vl.py", "Master key (Ed25519)"),
    ("vl_ephemeral_key", "scripts/generate_vl.py",
     "Ephemeral signing key (secp256k1)"),
    ("exclusion_ed25519", "scripts/sign_exclusion_list.py",
     "def sign_message_ed25519"),
    ("dockerfile_base", "Dockerfile", "FROM ubuntu:24.04"),
]

def main():
    if len(sys.argv) != 2:
        print("usage: inventory.py <checkout-dir>"); return 2
    root = sys.argv[1]
    head = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"],
                          capture_output=True, text=True)
    print("postfiatd_head:", head.stdout.strip() or "UNAVAILABLE")
    counts = {k: 0 for k in TERMS}
    files = 0
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in (".git", "build")]
        for f in fn:
            p = os.path.join(dp, f)
            try:
                if os.path.getsize(p) > 2_000_000:
                    continue
                txt = open(p, errors="ignore").read()
            except OSError:
                continue
            files += 1
            for k, pat in TERMS.items():
                counts[k] += len(re.findall(pat, txt, re.I))
    print("files_scanned:", files)
    for k in sorted(counts):
        print(f"{k}_hits: {counts[k]}")
    for label, rel, needle in ANCHORS:
        found = "ABSENT"
        p = os.path.join(root, rel)
        if os.path.isfile(p):
            for i, line in enumerate(open(p, errors="ignore"), 1):
                if needle in line:
                    found = f"{rel}:{i}: {line.strip()[:140]}"
                    break
        print(f"anchor_{label}: {found}")
    print("pq_release_signing_present:",
          "YES" if counts["ml_dsa_terms"] + counts["slh_dsa_terms"] else "NO")
    print("artifact_signing_present:",
          "YES" if counts["artifact_signing_terms"] else "NO")
    print("checksum_manifest_present:",
          "YES" if counts["checksum_manifest_terms"] else "NO")
    print("auto_update_present:",
          "YES" if counts["auto_update_terms"] else "NO")
    print("INVENTORY: OK")
    return 0

if __name__ == "__main__":
    sys.exit(main())
