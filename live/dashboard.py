"""Loopback-only Grafana viewer. Docker publishes no host ports.

One keep-alive connection to Grafana per docker exec, reused for asset requests.
The target container is fixed when the lab starts. Never relay browser credentials.
"""
import asyncio
import tempfile
from contextlib import suppress
from pathlib import Path

from aiohttp import ClientSession, ClientTimeout, UnixConnector, web


class Dashboard:
    url = None

    def __init__(self):
        self.pumps = set()
        self.runner = self.session = self.bridge = self.tmp = None

    async def open(self, container, project):
        await self.close()
        self.container = container
        try:
            self.tmp = tempfile.TemporaryDirectory(prefix="forge-view-")
            path = str(Path(self.tmp.name) / "grafana.sock")
            self.bridge = await asyncio.start_unix_server(self._tunnel, path)
            self.session = ClientSession(connector=UnixConnector(path=path, limit=8),
                                         timeout=ClientTimeout(total=40),trust_env=False)
            app = web.Application(client_max_size=1024**2)
            app.router.add_route("*", "/{path:.*}", self._request)
            self.runner = web.AppRunner(app, access_log=None, shutdown_timeout=1)
            await self.runner.setup()
            site = web.TCPSite(self.runner, "127.0.0.1", 0)
            await site.start()
            self.host = "127.0.0.1:" + str(self.runner.addresses[0][1])
            target = "/d/forge-live/checkout?from=now-5m&to=now&refresh=5s" if project else "/dashboards"
            self.url = "http://" + self.host + target
        except BaseException:
            await self.close()
            raise

    async def _request(self, request):
        if (request.host != self.host or not request.raw_path.startswith("/") or
                request.headers.get("Sec-Fetch-Site")=="cross-site"):
            raise web.HTTPForbidden()
        if request.method not in ("GET","HEAD"):
            if (request.method!="POST" or request.path!="/api/ds/query" or
                    request.headers.get("Origin")!="http://"+self.host):
                raise web.HTTPForbidden()
        if request.path.startswith("/api/live/"):
            raise web.HTTPNotFound()
        headers={k:request.headers[k] for k in ("Accept","Content-Type","X-Grafana-Org-Id")
                 if k in request.headers}
        async with self.session.request(request.method,"http://127.0.0.1:3000"+request.raw_path,
                data=await request.read() if request.can_read_body else None,
                headers=headers, allow_redirects=False) as response:
            result={k:response.headers[k] for k in ("Content-Type","Cache-Control","Content-Language")
                    if k in response.headers}
            redirect=response.headers.get("Location","")
            if redirect.startswith("/") and not redirect.startswith("//"):
                result["Location"]=redirect
            result.update({"X-Frame-Options":"DENY","X-Content-Type-Options":"nosniff",
                           "Referrer-Policy":"no-referrer","Cache-Control":"no-store"})
            return web.Response(status=response.status,headers=result,body=await response.read())

    async def _tunnel(self, reader, writer):
        job=asyncio.current_task()
        self.pumps.add(job)
        proc=None
        copies=[]
        async def copy(src,dst):
            while data:=await src.read(65536):
                dst.write(data)
                await dst.drain()
        try:
            proc=await asyncio.create_subprocess_exec("docker","exec","-i",self.container,
                "nc","-N","127.0.0.1","3000",stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL,
                start_new_session=True)
            copies=[asyncio.create_task(copy(reader,proc.stdin)),asyncio.create_task(copy(proc.stdout,writer))]
            await asyncio.wait(copies,return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in copies:
                task.cancel()
            await asyncio.gather(*copies,return_exceptions=True)
            writer.close()
            if proc:
                proc.stdin.close()
                if proc.returncode is None:
                    with suppress(ProcessLookupError):
                        proc.kill()
                await proc.wait()
            self.pumps.discard(job)

    async def close(self):
        self.url = None
        if self.runner:
            await self.runner.cleanup()
            self.runner=None
        if self.session:
            await self.session.close()
            self.session=None
        if self.bridge:
            self.bridge.close()
            await self.bridge.wait_closed()
            self.bridge=None
        jobs=tuple(self.pumps)
        for job in jobs:
            job.cancel()
        await asyncio.gather(*jobs,return_exceptions=True)
        if self.tmp:
            self.tmp.cleanup()
            self.tmp=None
