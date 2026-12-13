#!/usr/bin/env python3
"""Compile and run bench_release_sig.c + drill.py against a liboqs
build. Usage: run_benchmarks.py [scale] [bench|drill|all]
liboqs location: $LIBOQS_BUILD, else ./vendor/liboqs/build relative
to this script. Without it, prints UNMEASURED and exits 2; it never
fabricates numbers. Stdlib only.
SPDX-License-Identifier: MIT
"""
import os, platform, resource, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

def compile_c(src, exe, inc, lib):
    cmd = ["cc", "-O3", "-Wall", "-Wextra", "-I" + inc,
           os.path.join(HERE, src), lib, "-lcrypto", "-o", exe]
    print("compile_cmd:", " ".join(
        ["cc", "-O3", "-Wall", "-Wextra", "-I<liboqs>/include", src,
         "<liboqs>/lib/liboqs.a", "-lcrypto", "-o", os.path.basename(exe)]))
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout); print(r.stderr, file=sys.stderr)
        print("FATAL: compile failed for", src)
    return r.returncode

def main():
    scale = sys.argv[1] if len(sys.argv) > 1 else "1"
    mode = sys.argv[2] if len(sys.argv) > 2 else "all"
    build = os.environ.get("LIBOQS_BUILD") or os.path.join(
        HERE, "vendor", "liboqs", "build")
    lib = os.path.join(build, "lib", "liboqs.a")
    inc = os.path.join(build, "include")
    print("date_utc:", subprocess.run(
        ["date", "-u", "+%Y-%m-%dT%H:%M:%SZ"],
        capture_output=True, text=True).stdout.strip())
    print("platform:", platform.platform())
    print("machine:", platform.machine())
    print("python:", platform.python_version())
    cc = subprocess.run(["cc", "--version"], capture_output=True, text=True)
    print("cc:", cc.stdout.splitlines()[0] if cc.stdout else "UNAVAILABLE")
    print("liboqs_build:", "present" if os.path.isfile(lib) else "absent")
    if not os.path.isfile(lib):
        print("UNMEASURED: liboqs static library not found at "
              "vendor/liboqs/build/lib/liboqs.a (set LIBOQS_BUILD or "
              "build pinned liboqs 0.16.0; see README). No timing "
              "numbers are reported without the library.")
        return 2
    rc = 0
    with tempfile.TemporaryDirectory() as td:
        if mode in ("bench", "all"):
            exe = os.path.join(td, "bench_release_sig")
            if compile_c("bench_release_sig.c", exe, inc, lib):
                return 1
            r = subprocess.run([exe, scale], capture_output=True, text=True)
            sys.stdout.write(r.stdout); sys.stderr.write(r.stderr)
            rc = r.returncode
            if rc:
                return rc
        if mode in ("drill", "all"):
            exe = os.path.join(td, "release_sign")
            if compile_c("release_sign.c", exe, inc, lib):
                return 1
            r = subprocess.run(
                [sys.executable, os.path.join(HERE, "drill.py"), exe],
                capture_output=True, text=True)
            sys.stdout.write(r.stdout); sys.stderr.write(r.stderr)
            rc = r.returncode
    ru = resource.getrusage(resource.RUSAGE_CHILDREN)
    print(f"peak_child_rss_kib: {ru.ru_maxrss}")
    print("harness_exit_code:", rc)
    return rc

if __name__ == "__main__":
    sys.exit(main())
