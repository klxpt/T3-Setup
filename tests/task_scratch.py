"""Integration checks with disposable, real Linux scratch tasks."""

import json
from pathlib import Path
import runpy
import shlex
import signal
import subprocess
import time
import unittest
from unittest.mock import patch


TOOL = Path(__file__).resolve().parents[1] / "bin/task-scratch"
Q = shlex.quote(str(TOOL))


class ScratchTest(unittest.TestCase):
    def setUp(self):
        self.tasks = {}

    def add_task(self, output, names):
        created = json.loads(output.splitlines()[0])
        scratch = Path(created["reason"])
        self.tasks[scratch] = names
        return created["path"], scratch

    def tearDown(self):
        for scratch, names in self.tasks.items():
            for name in sorted(names, key=lambda value: value.count("/"), reverse=True):
                path = scratch / name
                if path.is_dir() and not path.is_symlink():
                    path.rmdir()
                else:
                    path.unlink(missing_ok=True)
            scratch.rmdir()
            (scratch.parent / "manifest.json").unlink()
            (scratch.parent / "lock").unlink()
            scratch.parent.rmdir()

    def task(self, script, names=(), *, auto=False, code=0):
        mode = ["--apply-on-success"] if auto else []
        result = subprocess.run(
            [TOOL, "run", *mode, "--", "bash", "-ec", script],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return self.add_task(result.stdout, names)

    def clean(self, ticket, apply=False, code=0):
        result = subprocess.run(
            [TOOL, "clean", ticket, *(["--apply"] if apply else [])],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return [json.loads(line) for line in result.stdout.splitlines()]

    def test_dry_run_apply_and_idempotence(self):
        ticket, scratch = self.task(f"printf fixture | {Q} write fixture", ("fixture",))
        file = scratch / "fixture"
        before = file.stat()
        manifest = scratch.parent / "manifest.json"
        manifest_before = manifest.stat()
        self.assertEqual(self.clean(ticket)[0]["action"], "eligible")
        self.assertEqual(file.stat(), before)
        self.assertEqual(manifest.stat(), manifest_before)
        self.assertEqual(self.clean(ticket, apply=True)[0]["action"], "removed")
        self.assertFalse(file.exists())
        self.assertEqual(self.clean(ticket, apply=True)[0]["reason"], "already absent")

    def test_keeps_changes_symlinks_unlisted_and_shared_items(self):
        ticket, scratch = self.task(
            f"""
            printf initial | {Q} write edited
            printf initial | {Q} write replaced
            printf initial | {Q} write shared
            {Q} keep shared
            {Q} mkdir container
            printf initial | {Q} write container/generated
            cd "$T3_TASK_SCRATCH_DIR"
            printf edited > edited
            printf user-file > unrelated
            rm replaced
            ln -s unrelated replaced
            printf outside-record > container/unlisted
            """,
            ("edited", "replaced", "shared", "container", "container/generated",
             "container/unlisted", "unrelated"),
        )
        reasons = {item["path"]: item["reason"] for item in self.clean(ticket, apply=True)}
        self.assertEqual(reasons["edited"], "changed since recording")
        self.assertEqual(reasons["replaced"], "symlink")
        self.assertEqual(reasons["shared"], "marked for preservation")
        self.assertEqual(reasons["container"], "contains unlisted entries")
        self.assertEqual((scratch / "unrelated").read_text(), "user-file")
        self.assertEqual((scratch / "container/generated").read_text(), "initial")

    def test_rejects_traversal_absolute_paths_and_other_task_manifest(self):
        other, foreign = self.task(f"printf foreign | {Q} write artifact", ("artifact",))
        ticket, scratch = self.task(
            f"""! {Q} mkdir ../escape
            ! {Q} mkdir /absolute
            ! {Q} clean {other} --apply
            printf own | {Q} write local""",
            ("local",),
        )
        manifest = scratch.parent / "manifest.json"
        state = json.loads(manifest.read_text())
        other_state = json.loads((foreign.parent / "manifest.json").read_text())
        for path in (str(foreign / "artifact"), f"../../{other}/files/artifact"):
            state["entries"][path] = other_state["entries"]["artifact"]
        manifest.write_text(json.dumps(state))
        result = self.clean(ticket, apply=True)
        self.assertEqual(sum("invalid relative path" in item["reason"] for item in result), 2)
        self.assertFalse((scratch / "local").exists())
        manifest.write_text(json.dumps(other_state))
        self.assertIn("different scratch directory", self.clean(ticket, apply=True, code=1)[0]["reason"])
        self.assertEqual((foreign / "artifact").read_text(), "foreign")

    def test_open_file_is_kept_until_released(self):
        ticket, scratch = self.task(f"printf busy | {Q} write active", ("active",))
        with (scratch / "active").open("rb") as file:
            self.assertIn("in use", self.clean(ticket, apply=True)[0]["reason"])
            self.assertEqual(file.read(), b"busy")
        self.assertEqual(self.clean(ticket, apply=True)[0]["action"], "removed")

    def test_only_listed_entries_are_pruned_from_a_directory(self):
        ticket, scratch = self.task(
            f"{Q} mkdir container; printf fixture | {Q} write container/generated; "
            f"printf busy | {Q} write container/active",
            ("container", "container/generated", "container/active"),
        )
        report = runpy.run_path(str(TOOL))["report"]
        # Some VPS processes hide their cwd/fds, so isolate only the visibility check here.
        with patch.dict(report.__globals__, {"process_use": lambda fd, directory: None}), patch("sys.stdout"):
            previous = signal.signal(signal.SIGIO, signal.SIG_IGN)
            try:
                # The kernel still checks the real open file. A partial apply can be retried.
                with (scratch / "container/active").open("rb"):
                    report(ticket, apply=True)
                    self.assertFalse((scratch / "container/generated").exists())
                    self.assertTrue((scratch / "container/active").exists())
                report(ticket, apply=True)
            finally:
                signal.signal(signal.SIGIO, previous)
        self.assertFalse((scratch / "container").exists())

    def test_protected_names_and_directory_in_use(self):
        ticket, scratch = self.task(
            f"""! {Q} mkdir .netrc
            ! {Q} mkdir debug.log.1
            ! {Q} mkdir credentials.yaml
            {Q} mkdir active""",
            ("active",),
        )
        result = subprocess.run(
            [TOOL, "clean", ticket, "--apply"], cwd=scratch / "active",
            capture_output=True, text=True, timeout=10, check=True,
        )
        self.assertIn("directory is in use", result.stdout)
        self.assertTrue((scratch / "active").is_dir())

    def test_rejects_mount_id_change(self):
        ticket, scratch = self.task(f"printf fixture | {Q} write fixture", ("fixture",))
        report = runpy.run_path(str(TOOL))["report"]
        namespace = report.__globals__
        mount = namespace["mount"]

        def artifact_mount(fd):
            return "different-mount" if Path(f"/proc/self/fd/{fd}").readlink() == scratch / "fixture" else mount(fd)

        with patch.dict(namespace, {"mount": artifact_mount}), patch("sys.stdout") as output:
            report(ticket, apply=True)
        self.assertIn("mount point", output.write.call_args_list[0].args[0])
        self.assertTrue((scratch / "fixture").exists())

    def test_automatic_cleanup_requires_success(self):
        _, good = self.task(f"printf ok | {Q} write good", ("good",), auto=True)
        self.assertFalse((good / "good").exists())
        for command, code in (("exit 7", 7), ("kill -TERM $$", 143)):
            ticket, scratch = self.task(
                f"printf inspect | {Q} write retained; {command}", ("retained",),
                auto=True, code=code,
            )
            self.assertEqual(self.clean(ticket, apply=True)[0]["reason"], "task did not finish successfully")
            self.assertEqual((scratch / "retained").read_text(), "inspect")

    def test_interruption_of_wrapper_retains_artifacts(self):
        command = f"printf inspect | {Q} write retained; printf 'ready\\n'; exec sleep 15"
        with subprocess.Popen(
            [TOOL, "run", "--apply-on-success", "--", "bash", "-ec", command],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        ) as process:
            ticket, scratch = self.add_task(process.stdout.readline(), ("retained",))
            self.assertEqual(process.stdout.readline(), "ready\n")
            process.terminate()
            process.communicate(timeout=10)
        self.assertEqual(process.returncode, 143)
        self.assertEqual(self.clean(ticket, apply=True)[0]["reason"], "task did not finish successfully")
        self.assertTrue((scratch / "retained").exists())

    def test_detached_worker_can_still_read_its_fixture(self):
        worker = 'cd "$T3_TASK_SCRATCH_DIR"; touch ready; sleep 1; cat retained > finished'
        ticket, scratch = self.task(
            f"printf inspect | {Q} write retained; "
            f"setsid bash -ec {shlex.quote(worker)} </dev/null >/dev/null 2>&1 & "
            'while [ ! -e "$T3_TASK_SCRATCH_DIR/ready" ]; do sleep .01; done',
            ("retained", "ready", "finished"), auto=True, code=1,
        )
        self.assertEqual(self.clean(ticket, apply=True)[-1]["reason"], "task did not finish successfully")
        for _ in range(50):
            if (scratch / "finished").exists():
                break
            time.sleep(.05)
        self.assertEqual((scratch / "finished").read_text(), "inspect")


if __name__ == "__main__":
    unittest.main()
