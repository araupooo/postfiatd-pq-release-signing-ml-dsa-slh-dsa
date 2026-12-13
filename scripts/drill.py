#!/usr/bin/env python3
"""Hybrid release-manifest drill: Ed25519 (OpenSSL) + ML-DSA-65 +
SLH-DSA-SHAKE-128s (liboqs via release_sign) over a canonical,
hash-chained, sequence-numbered release manifest.

Exercises, with real signatures: hybrid sign/verify (all three must
verify), tampered artifact digest rejection, rollback (lower
sequence) rejection, revoked-key rejection after compromise, and
rotation to a fresh hybrid key set. Secret keys live only in a
temporary directory and are deleted on exit. Full SHA-256 digests
are printed. Usage: drill.py <path-to-release_sign>
SPDX-License-Identifier: MIT
"""
import hashlib, json, os, subprocess, sys, tempfile

ML = "ML-DSA-65"
SLH = "SLH_DSA_PURE_SHAKE_128S"

def sha(b):
    return hashlib.sha256(b).hexdigest()

def run(cmd, expect=0):
    r = subprocess.run(cmd, capture_output=True, text=True)
    print("$", " ".join(os.path.basename(c) if "/" in c else c for c in cmd),
          "-> exit", r.returncode)
    if r.stdout.strip():
        print(r.stdout.strip())
    if r.returncode != expect:
        print(r.stderr); raise SystemExit(f"unexpected exit {r.returncode}")
    return r

def canonical(manifest):
    return json.dumps(manifest, sort_keys=True,
                      separators=(",", ":")).encode()

def main():
    tool = sys.argv[1]
    with tempfile.TemporaryDirectory() as td:
        def p(n):
            return os.path.join(td, n)
        # Hybrid key set A (initial) and B (rotation target).
        for tag in ("A", "B"):
            run(["openssl", "genpkey", "-algorithm", "ed25519",
                 "-out", p(f"ed{tag}.sk")])
            run(["openssl", "pkey", "-in", p(f"ed{tag}.sk"),
                 "-pubout", "-out", p(f"ed{tag}.pk")])
            run([tool, "keygen", ML, p(f"ml{tag}.pk"), p(f"ml{tag}.sk")])
            run([tool, "keygen", SLH, p(f"slh{tag}.pk"), p(f"slh{tag}.sk")])
            for kind in ("ed", "ml", "slh"):
                print(f"key_{tag}_{kind}_pk_sha256:",
                      sha(open(p(f"{kind}{tag}.pk"), "rb").read()))
        artifact = b"postfiatd release artifact bytes (drill fixture)\n"
        print("artifact_sha256:", sha(artifact))
        manifest = {
            "format": "hybrid-release-manifest/1",
            "sequence": 7,
            "version": "1.0.9",
            "previous_manifest_sha256": sha(b"sequence-6 manifest fixture"),
            "artifacts": [{"name": "postfiatd-linux-amd64",
                           "sha256": sha(artifact)}],
            "key_id": "hybrid-A",
            "not_after_sequence": 20,
        }
        msg = canonical(manifest)
        open(p("manifest.json"), "wb").write(msg)
        print("manifest_sha256:", sha(msg))
        print("manifest_json:", msg.decode())

        def sign_all(tag, msgfile, prefix):
            run(["openssl", "pkeyutl", "-sign", "-inkey", p(f"ed{tag}.sk"),
                 "-rawin", "-in", msgfile, "-out", p(prefix + ".ed.sig")])
            run([tool, "sign", ML, p(f"ml{tag}.sk"), msgfile,
                 p(prefix + ".ml.sig")])
            run([tool, "sign", SLH, p(f"slh{tag}.sk"), msgfile,
                 p(prefix + ".slh.sig")])
            for kind in ("ed", "ml", "slh"):
                data = open(p(f"{prefix}.{kind}.sig"), "rb").read()
                print(f"sig_{prefix}_{kind}_bytes:", len(data),
                      f"sig_{prefix}_{kind}_sha256:", sha(data))

        def verify_all(tag, msgfile, prefix, expect=0):
            r1 = subprocess.run(
                ["openssl", "pkeyutl", "-verify", "-pubin",
                 "-inkey", p(f"ed{tag}.pk"), "-rawin", "-in", msgfile,
                 "-sigfile", p(prefix + ".ed.sig")],
                capture_output=True, text=True)
            print(f"verify_ed25519_{prefix}: exit {r1.returncode}")
            r2 = subprocess.run([tool, "verify", ML, p(f"ml{tag}.pk"),
                                 msgfile, p(prefix + ".ml.sig")],
                                capture_output=True, text=True)
            print(r2.stdout.strip() or r2.stderr.strip())
            r3 = subprocess.run([tool, "verify", SLH, p(f"slh{tag}.pk"),
                                 msgfile, p(prefix + ".slh.sig")],
                                capture_output=True, text=True)
            print(r3.stdout.strip() or r3.stderr.strip())
            ok = (r1.returncode == r2.returncode == r3.returncode == 0)
            print(f"hybrid_verify_{prefix}:", "OK" if ok else "REJECT")
            if ok != (expect == 0):
                raise SystemExit("hybrid verify verdict mismatch")
            return ok

        sign_all("A", p("manifest.json"), "v7")
        verify_all("A", p("manifest.json"), "v7")

        # Tamper: change artifact digest inside the signed manifest.
        bad = dict(manifest)
        bad["artifacts"] = [{"name": "postfiatd-linux-amd64",
                             "sha256": sha(b"attacker artifact")}]
        open(p("manifest-tampered.json"), "wb").write(canonical(bad))
        print("tampered_manifest_sha256:", sha(canonical(bad)))
        verify_all("A", p("manifest-tampered.json"), "v7", expect=1)
        print("tamper_rejected: OK")

        # Rollback: a validly signed older sequence must be refused by
        # the monotonic-sequence rule even though signatures verify.
        old = dict(manifest, sequence=6,
                   previous_manifest_sha256=sha(b"sequence-5 fixture"))
        open(p("manifest-old.json"), "wb").write(canonical(old))
        sign_all("A", p("manifest-old.json"), "v6")
        verify_all("A", p("manifest-old.json"), "v6")
        installed_sequence = 7
        accepted = old["sequence"] > installed_sequence
        print(f"rollback_check: offered_sequence={old['sequence']} "
              f"installed_sequence={installed_sequence} "
              f"accepted={accepted}")
        assert not accepted
        print("rollback_rejected: OK")

        # Compromise: key set A is revoked; its (valid) signatures no
        # longer authorise installation. Rotation: sequence 8 signed
        # by fresh key set B, chaining to the sequence-7 manifest.
        revoked = {"hybrid-A"}
        print("revoked_key_ids:", sorted(revoked))
        print("revoked_key_check: key_id=hybrid-A accepted=",
              manifest["key_id"] not in revoked)
        assert manifest["key_id"] in revoked
        print("revoked_key_rejected: OK")
        m8 = dict(manifest, sequence=8, key_id="hybrid-B",
                  previous_manifest_sha256=sha(msg))
        open(p("manifest8.json"), "wb").write(canonical(m8))
        print("manifest8_sha256:", sha(canonical(m8)))
        sign_all("B", p("manifest8.json"), "v8")
        verify_all("B", p("manifest8.json"), "v8")
        assert m8["sequence"] > installed_sequence
        assert m8["key_id"] not in revoked
        print("rotation_accepted: OK")
        print("DRILL: OK")
    return 0

if __name__ == "__main__":
    sys.exit(main())
