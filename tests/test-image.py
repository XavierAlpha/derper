#!/usr/bin/env python3
"""Smoke-test the image entrypoint and actual TLS startup."""

import json
from pathlib import Path
import re
import subprocess
import sys
import time
import unittest

IMAGE = sys.argv.pop(1) if len(sys.argv) > 1 else "derper:local"
ROOT = Path(__file__).resolve().parents[1]


def docker(*args, check=True):
    return subprocess.run(
        ["docker", *args], check=check, capture_output=True, text=True, timeout=60
    )


class ImageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        config = json.loads(docker("image", "inspect", IMAGE).stdout)[0]["Config"]
        cls.defaults = dict(item.split("=", 1) for item in config["Env"])
        cls.mapping = dict(re.findall(
            r'"-([a-z0-9-]+)=\$\{?([A-Z_]+)(?::-)?\}?"',
            (ROOT / "entrypoint.sh").read_text(),
        ))

    def test_help_and_version_need_no_writable_files(self):
        for args in (("-help",), ("-version",), ("derper", "-version")):
            result = docker("run", "--rm", "--read-only", IMAGE, *args)
            self.assertTrue(result.stdout or result.stderr)
        result = docker(
            "run", "--rm", "--read-only", "-e", "VERSION_FLAG=true", IMAGE
        )
        self.assertTrue(result.stdout.strip())

    def test_environment_arguments_and_cli_overrides(self):
        # A probe replaces only the binary, while the image's actual entrypoint
        # and default environment remain in use.
        probe = r"""
mkdir /tmp/probe
cat > /tmp/probe/derper <<'SH'
#!/bin/sh
printf '%s\0' "$@"
SH
chmod +x /tmp/probe/derper
PATH="/tmp/probe:$PATH" exec /entrypoint.sh "$@"
"""
        values = {
            "FLAGHOME": "https://example.com/a path?q=$x&literal=*.crt",
            "CONFIG_PATH": "/tmp/config with spaces/key.json",
            "CERT_DIR": "/tmp/certs with spaces",
            "VERIFY_CLIENTS": "false",
            "RUN_STUN": "false",
            "DISALLOW_APP_NAMES": "one,two",
        }
        env = [arg for k, v in values.items() for arg in ("-e", f"{k}={v}")]
        result = docker(
            "run", "--rm", "--entrypoint", "sh", *env, IMAGE, "-c", probe,
            "probe", "-http-port=-1", "-home=blank",
        )
        args = result.stdout.rstrip("\0").split("\0")
        self.assertEqual(args[-2:], ["-http-port=-1", "-home=blank"])
        for flag, var in self.mapping.items():
            if flag != "acme-eab-rollover":
                self.assertIn(f"-{flag}={values.get(var, self.defaults.get(var, ''))}", args)
        self.assertEqual(len(args), len(self.mapping) - 1 + 2)
        self.assertEqual(
            docker("run", "--rm", "--read-only", IMAGE, "sh", "-c", "printf shell").stdout,
            "shell",
        )

    def test_tls_startup_and_pid_one(self):
        for hostname in ("127.0.0.1", "2001:db8::1"):
            with self.subTest(hostname=hostname):
                cid = docker(
                    "run", "-d", "-e", f"HOSTNAME={hostname}", "-e", "ADDR=:8443",
                    "-e", "HTTP_PORT=-1", "-e", "VERIFY_CLIENTS=false",
                    "-e", "RUN_STUN=false", IMAGE,
                ).stdout.strip()
                try:
                    for _ in range(30):
                        response = docker(
                            "exec", cid, "wget", "-q", "-O", "/dev/null",
                            "--no-check-certificate", "https://127.0.0.1:8443/derp/probe",
                            check=False,
                        )
                        if response.returncode == 0:
                            break
                        if docker("inspect", "--format", "{{.State.Running}}", cid).stdout.strip() != "true":
                            self.fail(docker("logs", cid).stderr)
                        time.sleep(0.2)
                    else:
                        self.fail(docker("logs", cid).stderr + response.stderr)
                    self.assertEqual(
                        docker("exec", cid, "cat", "/proc/1/comm").stdout.strip(), "derper"
                    )
                finally:
                    docker("rm", "-f", cid)


if __name__ == "__main__":
    unittest.main(verbosity=2)
