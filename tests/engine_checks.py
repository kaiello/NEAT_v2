"""R69. Focused Linux local-engine controls with the pinned driver installed."""
import os
import unittest
from unittest.mock import patch

from neat import local


class Engine(unittest.TestCase):
    def test_default_and_explicit_engine(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(local.engine(), "podman")
            os.environ["NEAT_LOCAL_ENGINE"] = "docker"
            self.assertEqual(local.engine(), "docker")
            for value in ("", "docker --host example", "other"):
                os.environ["NEAT_LOCAL_ENGINE"] = value
                with self.assertRaises(ValueError):
                    local.engine()

    def test_native_gate_forces_podman(self):
        from pathlib import Path
        import sys
        with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "tools"), *sys.path]):
            import check_card6b
        with patch.dict(os.environ, {"NEAT_LOCAL_ENGINE": "docker"}), \
                patch.object(check_card6b.subprocess, "run") as child:
            check_card6b.python("-V")
            self.assertEqual(child.call_args.kwargs["env"]["NEAT_LOCAL_ENGINE"], "podman")

    def test_docker_endpoint_and_config_are_isolated(self):
        ambient = dict(DOCKER_HOST="tcp://other", DOCKER_CONTEXT="other", DOCKER_CONFIG="other",
                       DOCKER_TLS_VERIFY="1", HOME="other")
        with patch.dict(os.environ, ambient), patch.object(local.subprocess, "check_output") as run:
            local.pod("docker", "info")
            args = run.call_args.args[0]
            self.assertEqual(args[:3], ("docker", "--host", "unix:///var/run/docker.sock"))
            env = run.call_args.kwargs["env"]
            self.assertFalse(any(env.get(k) == v for k, v in ambient.items()))
            self.assertGreater(run.call_args.kwargs["timeout"], 0)

    def test_native_remote_override_cannot_choose_a_host(self):
        with patch.dict(os.environ, {"CONTAINER_HOST": "ssh://other"}), \
                patch.object(local.subprocess, "check_output") as run:
            with self.assertRaises(ValueError):
                local.pod("podman", "info")
            run.assert_not_called()

    def test_malformed_id_and_timeout_cleanup_by_ownership(self):
        from subprocess import TimeoutExpired
        for result, error in (("malformed", RuntimeError), (TimeoutExpired("run", 1), TimeoutExpired)):
            with self.subTest(error=error), patch.dict(os.environ, {"NEAT_LOCAL_ENGINE": "podman"}), \
                    patch.object(local, "cleanup", create=True) as cleanup, \
                    patch.object(local, "pod", side_effect=[result]) as run:
                with self.assertRaises(error), local.sandbox():
                    self.fail()
                args = run.call_args.args
                cleanup.assert_called_once()
                runtime, owner, name = cleanup.call_args.args
                self.assertEqual(runtime, "podman")
                self.assertEqual(name, args[args.index("--name") + 1])
                self.assertIn("neat.run=" + owner, args)
                self.assertIn("NEO4J_dbms_usage__report_enabled=false", args)
                self.assertIn("127.0.0.1::7687", args)
                self.assertIn("--pull=never", args)

    def test_cleanup_rejects_foreign_or_unverified_names(self):
        owner = "a" * 32
        foreign = "f" * 64 + " neat-test-" + "b" * 32 + "-" + "c" * 32
        with patch.object(local, "pod", return_value=foreign) as run:
            with self.assertRaises(ValueError):
                local.cleanup("docker", "bad-owner")
            run.assert_not_called()
            with self.assertRaises(RuntimeError):
                local.cleanup("docker", owner)
            run.assert_called_once()
            self.assertIn("label=neat.run=" + owner, run.call_args.args)

    def test_failed_removal_or_leftover_blocks_success(self):
        from subprocess import CalledProcessError
        owner = "a" * 32
        cid = "f" * 64
        row = cid + " neat-test-" + owner + "-" + "b" * 32
        for result, error in (([row, CalledProcessError(1, "rm")], CalledProcessError),
                              ([row, "", row], RuntimeError)):
            with patch.object(local, "pod", side_effect=result) as run:
                with self.assertRaises(error):
                    local.cleanup("podman", owner)
                self.assertIn("rm", run.call_args_list[1].args)
                self.assertIn(cid, run.call_args_list[1].args)

    def test_windows_podman_only_uses_verified_local_machine(self):
        import json
        import sys
        item = dict(Name="approved", Default=True, IsMachine=True, URI="ssh://localhost")
        with patch.object(sys, "platform", "win32"), patch.dict(os.environ, {}, clear=True), \
                patch.object(local.subprocess, "check_output") as run:
            for change in (dict(URI="ssh://elsewhere"), dict(IsMachine=False)):
                run.return_value = json.dumps([{**item, **change}])
                with self.assertRaises(ValueError):
                    local.pod("podman", "info")
            run.side_effect = [json.dumps([item]), "ok"]
            self.assertEqual(local.pod("podman", "info"), "ok")
            self.assertEqual(run.call_args.args[0], ("podman", "--connection", "approved", "info"))
