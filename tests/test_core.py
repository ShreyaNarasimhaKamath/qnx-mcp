import os
import tempfile
import unittest
from pathlib import Path

from qnx_mcp import core


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["QNX_MCP_WORKSPACE"] = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_safe_path_inside(self):
        self.assertTrue(str(core.safe_path("a/b.c")).startswith(str(Path(self.tmp.name).resolve())))

    def test_safe_path_escape(self):
        with self.assertRaises(ValueError):
            core.safe_path("../../etc/passwd")

    def test_build_command(self):
        cmd = core.build_command("qcc", ["a.c"], "out", "x86_64", ["socket"])
        self.assertEqual(cmd[:2], ["qcc", "-Vgcc_ntox86_64"])
        self.assertIn("-lsocket", cmd)
        self.assertEqual(cmd[cmd.index("-o") + 1], "out")

    def test_build_command_aarch64(self):
        self.assertIn("-Vgcc_ntoaarch64le", core.build_command("qcc", ["a.c"], "o", "aarch64"))

    def test_bad_arch_and_lib(self):
        with self.assertRaises(ValueError):
            core.build_command("qcc", ["a.c"], "o", "mips")
        with self.assertRaises(ValueError):
            core.build_command("qcc", ["a.c"], "o", "x86_64", ["x; rm -rf /"])

    def test_sdp_env(self):
        root = Path(self.tmp.name) / "sdp"
        import sys
        sub = "win64" if sys.platform.startswith("win") else "linux"
        (root / "host" / sub / "x86_64" / "usr" / "bin").mkdir(parents=True)
        (root / "target" / "qnx").mkdir(parents=True)
        env = core.sdp_env(root)
        self.assertTrue(env["QNX_HOST"].endswith("x86_64"))
        self.assertTrue(env["QNX_TARGET"].endswith("qnx"))

    def test_target_ssh_cmd(self):
        t = core.Target(host="h", port=22, user="u")
        cmd = t.ssh_cmd("uname -a")
        self.assertEqual(cmd[0], "ssh")
        self.assertIn("u@h", cmd)
        self.assertEqual(cmd[-1], "uname -a")

    def test_to_wsl_path(self):
        self.assertEqual(core.to_wsl_path("C:\\qnx\\a b\\f"), "/mnt/c/qnx/a b/f")
        self.assertEqual(core.to_wsl_path("/tmp/x"), "/tmp/x")

    def test_wsl_commands(self):
        t = core.Target(host="h", port=22, user="u", via_wsl=True)
        self.assertEqual(t.ssh_cmd("id")[:3], ["wsl.exe", "--exec", "/usr/bin/ssh"])
        scp = t.scp_cmd("C:\\w\\bin\\x", "/tmp/x")
        self.assertEqual(scp[2], "/usr/bin/scp")
        self.assertIn("/mnt/c/w/bin/x", scp)
        self.assertIn("UserKnownHostsFile=/dev/null", scp)

    def test_remote_command_sudo(self):
        self.assertEqual(core.remote_command("slay x", sudo=True), "sudo -n slay x")
        self.assertEqual(core.remote_command("ls"), "ls")

    def test_write_and_list(self):
        core.write_file("src/x.c", "int main(){return 0;}\n")
        self.assertIn("src/x.c", core.list_workspace()["files"])

    def test_deploy_rejects_unsafe_remote(self):
        core.write_file("bin/x", "x")
        self.assertFalse(core.deploy("bin/x", "/tmp; reboot")["ok"])


if __name__ == "__main__":
    unittest.main()
