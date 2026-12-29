"""Regression tests for the HTTP laboratory lifecycle. No Docker or persistent DB."""

import json
import sqlite3
import unittest
from unittest.mock import AsyncMock, patch

from aiohttp import web
from aiohttp.test_utils import make_mocked_request

from runtime import Lab

from test_support import server


class SessionChecks(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.lab = Lab(False)
        self.lab.name = "instance-B"
        self.lab.uid = "76-add"
        for attr in ("start", "stop", "edit", "check"):
            setattr(self.lab, attr, AsyncMock())
        self.enterContext(patch.object(server, "lab", self.lab))
        self.enterContext(patch.dict(server.os.environ, FORGE_READ="0"))
        self.enterContext(patch.object(server, "db", sqlite3.connect(":memory:")))
        self.addCleanup(server.db.close)
        server.db.execute(
            "CREATE TABLE progress(id TEXT PRIMARY KEY, attempts INTEGER, done INTEGER)"
        )

    async def request(self, op, uid="76-add", run="instance-B", body="", rev=""):
        headers = {
            "X-Run": run,
            "X-Revision": rev,
            "Host": server.HOST,
            "Origin": "http://" + server.HOST,
            "X-Forge": server.TOKEN,
        }
        req = make_mocked_request(
            "POST",
            "/" + op + "/" + uid,
            headers=headers,
            match_info={"op": op, "uid": uid},
        )
        req._read_bytes = body.encode()
        response = await server.guard(req, server.action)
        return response.status, json.loads(response.text)

    async def test_old_tab_cannot_modify_or_replace_lab(self):
        for op in ("reset", "stop", "start", "check", "submit", "save", "load", "overview"):
            self.assertEqual((await self.request(op, run="instance-A"))[0], 409)
            self.assertEqual((await self.request(op, uid="76-batch"))[0], 409)
        for action in (self.lab.start, self.lab.stop, self.lab.check, self.lab.edit):
            action.assert_not_awaited()

    async def test_external_change_requires_current_revision(self):
        self.lab.edit.return_value = "terminal edit"
        status, data = await self.request(
            "save", body="draft", rev=server.revision("original")
        )
        self.assertEqual(status, 409)
        self.assertTrue(data["conflict"])
        self.assertEqual(self.lab.edit.await_count, 1)
        self.lab.edit.return_value = "later edit"
        status, updated = await self.request("save", body="draft", rev=data["revision"])
        self.assertEqual(status, 409)
        status, result = await self.request(
            "save", body="draft", rev=updated["revision"]
        )
        self.assertEqual(status, 200)
        self.lab.edit.assert_awaited_with("solution.go", "draft")
        self.assertEqual(result["revision"], server.revision("draft"))

    async def test_editor_conflict_does_not_grade_or_count(self):
        self.lab.edit.return_value = "terminal"
        code, result = await self.request("submit", body="draft", rev=server.revision("old"))
        self.assertEqual(code, 409)
        self.assertEqual(result["revision"], server.revision("terminal"))
        self.lab.edit.assert_awaited_once_with("solution.go", allow_missing=True)
        self.lab.check.assert_not_awaited()
        self.assertEqual(server.db.execute("SELECT count(*) FROM progress").fetchone(), (0,))

    async def test_editor_submit_grades_saved_text_under_lock(self):
        current = "original"

        async def edit(file, text=None, **options):
            nonlocal current
            self.assertTrue(self.lab.lock.locked())
            if text is not None:
                current = text
            return current

        async def grade(task):
            self.assertTrue(self.lab.lock.locked())
            return current == "answer", "wrong"

        self.lab.edit.side_effect = edit
        self.lab.check.side_effect = grade
        for text, expected in [("answer", [1, 1]), ("", [2, 1])]:
            code, result = await self.request("submit", body=text, rev=server.revision(current))
            self.assertEqual(code, 200)
            self.assertEqual(current, text)
            self.assertEqual(result["revision"], server.revision(text))
            self.assertEqual(result["ok"], text == "answer")
            self.assertEqual(result["progress"], expected)

    async def test_terminal_check_never_writes_editor(self):
        self.lab.check.return_value = (True, "")
        code, result = await self.request("check")
        self.assertEqual(code, 200)
        self.assertEqual(result["progress"], [1, 1])
        self.lab.edit.assert_not_awaited()

    async def test_expired_session(self):
        self.lab.name = self.lab.uid = None
        status, data = await self.request("check")
        self.assertEqual(status, 409)
        self.assertTrue(data["expired"])
        self.lab.check.assert_not_awaited()

    async def test_pass_retained_after_failure(self):
        self.lab.check.side_effect = [(True, ""), (False, "wrong")]
        for _ in range(2):
            self.assertEqual((await self.request("check"))[0], 200)
        self.assertEqual(
            server.db.execute("SELECT * FROM progress").fetchall(), [("76-add", 2, 1)]
        )

    async def test_localhost_redirect_and_invalid_host(self):
        with self.assertRaises(web.HTTPFound) as ctx:
            await server.guard(
                make_mocked_request("GET", "/", headers={"Host": "localhost:7840"}),
                server.index,
            )
        self.assertEqual(ctx.exception.location, "http://127.0.0.1:7840/")
        with self.assertRaises(web.HTTPForbidden):
            await server.guard(
                make_mocked_request("GET", "/", headers={"Host": "invalid.test"}),
                server.index,
            )

    async def test_deep_links(self):
        for path in ("/tracks/linux", "/careers/backend", "/learn/76-add/theory", "/learn/01-pwd/task"):
            req=make_mocked_request("GET",path,headers={"Host":server.HOST},app=server.app)
            match=await server.app.router.resolve(req)
            self.assertIs(match.handler,server.index)
        with self.assertRaises(web.HTTPFound) as ctx:
            await server.guard(make_mocked_request("GET","/learn/76-add/notes?career=backend",
                headers={"Host":"localhost:7840"}),server.index)
        self.assertEqual(ctx.exception.location,"http://127.0.0.1:7840/learn/76-add/notes?career=backend")

    async def test_reserve_snapshot(self):
        self.lab.uid = "60-reserve"
        self.lab.check.return_value = (True, "")
        self.lab.edit.return_value = "saved in terminal"
        status, payload = await self.request("check", uid=self.lab.uid)
        self.assertEqual(status, 200)
        self.assertEqual(payload["solution"], "saved in terminal")


if __name__ == "__main__":
    unittest.main()
