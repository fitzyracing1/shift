import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
sys.path.insert(0, SRC)

from shift_hub import cli  # noqa: E402


def run(*args):
    return subprocess.run([sys.executable, "-m", "shift_hub"] + list(args), capture_output=True, text=True,
                          env=dict(os.environ, PYTHONPATH=SRC), timeout=30)


class HubTests(unittest.TestCase):
    def test_list(self):
        p = run()
        self.assertEqual(p.returncode, 0, p.stderr)
        for repo in ("shift-mcp", "shift-connect", "shift-live", "shift-bridge"):
            self.assertIn("https://github.com/fitzyracing1/" + repo, p.stdout)
        p = run("list", "--json")
        data = json.loads(p.stdout)
        self.assertEqual(sorted(data), ["bridge", "connect", "live", "mcp"])

    def test_resolve_option(self):
        self.assertEqual(cli.resolve_option("1"), "mcp")
        self.assertEqual(cli.resolve_option("shift-live"), "live")
        self.assertEqual(cli.resolve_option(" Bridge "), "bridge")
        with self.assertRaises(ValueError):
            cli.resolve_option("nope")

    def test_install_dry_run(self):
        p = run("install", "connect", "--dry-run")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("pip install git+https://github.com/fitzyracing1/shift-connect.git", p.stdout)
        p = run("install", "4", "--method", "clone", "--dry-run")
        self.assertIn("git clone https://github.com/fitzyracing1/shift-bridge.git", p.stdout)
        p = run("install", "bogus", "--dry-run")
        self.assertEqual(p.returncode, 2)

    def test_check(self):
        p = run("check", "--json")
        data = json.loads(p.stdout)
        self.assertIn("tools", data)
        self.assertTrue(data["python_ok"])
        rep = cli.check_prereqs()
        self.assertIsInstance(rep["notes"], list)

    def test_install_script(self):
        script = os.path.join(ROOT, "scripts", "install.sh")
        subprocess.run(["sh", "-n", script], check=True)
        p = subprocess.run(["sh", script], capture_output=True, text=True, timeout=10)
        self.assertEqual(p.returncode, 0)
        self.assertIn("shift-bridge", p.stdout)
        p = subprocess.run(["sh", script, "bogus"], capture_output=True, text=True, timeout=10)
        self.assertEqual(p.returncode, 2)

    def test_readme_links(self):
        with open(os.path.join(ROOT, "README.md")) as fh:
            text = fh.read()
        for repo in ("shift-mcp", "shift-connect", "shift-live", "shift-bridge"):
            self.assertIn("https://github.com/fitzyracing1/" + repo, text)


if __name__ == "__main__":
    unittest.main()
