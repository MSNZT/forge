"""Runs inside the student container before the terminal is attached."""

import socket, struct, sys, urllib.request as url, base64, time


def check(mode):
    if mode.startswith("http"):
        with url.urlopen(mode, timeout=2) as res:
            assert res.status == 200
    elif mode == "rabbit":
        with socket.create_connection(("127.0.0.1", 5672), 2) as s:
            s.sendall(b"AMQP\x00\x00\x09\x01")
            assert s.recv(1) == b"\x01"
        req = url.Request(
            "http://127.0.0.1:15672/api/overview",
            headers={
                "Authorization": "Basic " + base64.b64encode(b"guest:guest").decode()
            },
        )
        with url.urlopen(req, timeout=2) as res:
            assert res.status == 200
    elif mode == "kafka":
        # ApiVersions v0. Check response correlation and error code.
        with socket.create_connection(("127.0.0.1", 9092), 2) as s:
            s.sendall(struct.pack(">ihhih", 10, 18, 0, 72, 0))
            size, corr, err = struct.unpack(">iih", s.makefile("rb").read(10))
            assert size >= 10 and corr == 72 and not err
    else:
        raise ValueError(mode)


until = time.monotonic() + 115
while True:
    try:
        check(sys.argv[1])
        break
    except Exception:
        if time.monotonic() >= until:
            raise
        time.sleep(0.65)
