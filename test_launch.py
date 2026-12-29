"""Launch regression checks without Docker or persistent progress."""

import json
import build_images
import unittest
from unittest.mock import AsyncMock, patch
from aiohttp.test_utils import make_mocked_request
from runtime import Lab, LabError

from test_support import server


class LaunchChecks(unittest.IsolatedAsyncioTestCase):
    async def test_cached_go(self):
        with patch("runtime.docker", AsyncMock(return_value=(0, ""))) as docker:
            await Lab(False).prepare_image("go")
            self.assertEqual(docker.await_count, 1)
            self.assertEqual(docker.await_args.args[:2], ("image", "inspect"))

    async def test_nested_engine(self):
        lab = Lab(True)
        lab.transfer = AsyncMock()
        with patch("runtime.docker", AsyncMock(return_value=(0, ""))) as docker:
            await lab.start(server.tasks["18-limit"])
            run = next(c.args for c in docker.await_args_list if c.args[0] == "run")
            self.assertIn("--cgroupns=private", run)
            self.assertEqual(run[-1], build_images.SPECS["engine"][0])
            self.assertNotIn("--entrypoint", run)
            await lab.stop()

    async def test_linux_only(self):
        async def missing(*args, **kw):
            return (int(args[0] == "image"), "")

        with patch("runtime.docker", AsyncMock(side_effect=missing)) as docker:
            await Lab(False).prepare_image("linux")
            self.assertEqual(
                [c.args[0] for c in docker.await_args_list],
                ["image", "image", "pull", "build"],
            )

    async def test_missing_cli(self):
        with patch("server.shutil.which", return_value=None):
            with self.assertRaisesRegex(LabError, "Docker CLI"):
                await server.check_host({})
        with patch("server.shutil.which", side_effect=lambda name: name == "docker"):
            with self.assertRaisesRegex(LabError, "kind"):
                await server.check_host({"kind": True})

    async def test_confirmation(self):
        lab = Lab(False)
        uid = next(k for k, t in server.tasks.items() if t["engine"])

        async def launch(t):
            self.assertTrue(lab.allow_engine)

        lab.start = AsyncMock(side_effect=launch)
        lab.edit = AsyncMock(return_value="")

        def req(token=""):
            return make_mocked_request(
                "POST",
                "/start/" + uid,
                match_info={"op": "start", "uid": uid},
                headers={"X-Approval": token},
            )

        with (
            patch.object(server, "lab", lab),
            patch("server.shutil.which", return_value="docker"),
            patch(
                "server.docker", AsyncMock(return_value=(0, "linux|hostid"))
            ) as docker,
            patch.dict(
                server.os.environ, DOCKER_CONTEXT="colima-forge", FORGE_READ="0"
            ),
        ):
            r = await server.action(req())
            self.assertEqual(r.status, 428)
            token = json.loads(r.text)["approval"]
            docker.return_value = (0, "linux|other")
            self.assertEqual((await server.action(req(token))).status, 428)
            lab.start.assert_not_awaited()
            docker.return_value = (0, "linux|hostid")
            self.assertEqual((await server.action(req(token))).status, 200)
            lab.start.assert_awaited_once()
            self.assertFalse(lab.allow_engine)


class InterruptChecks(unittest.IsolatedAsyncioTestCase):
    async def test_cancel_during_removal_waits_for_cleanup(self):
        import asyncio
        from verify import finish_lab

        started = asyncio.Event()
        release = asyncio.Event()
        removed = asyncio.Event()

        async def stop():
            started.set()
            await release.wait()
            removed.set()

        lab = Lab(False)
        lab.stop = AsyncMock(side_effect=stop)
        job = asyncio.create_task(finish_lab(lab))
        await asyncio.wait_for(started.wait(), 2)
        job.cancel()
        await asyncio.sleep(0)
        release.set()
        with self.assertRaises(asyncio.CancelledError):
            await job
        lab.stop.assert_awaited_once()
        self.assertTrue(removed.is_set())
