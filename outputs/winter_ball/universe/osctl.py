"""Minimal client for OpenSpace's local TCP JSON API (port 4681, localhost only)."""
import json, socket, sys, itertools

class OS:
    def __init__(self, host="127.0.0.1", port=4681):
        self.s = socket.create_connection((host, port), timeout=120)
        self.f = self.s.makefile("r")
        self.ids = itertools.count(1)
        hs = {"type": "apiHandshake", "apiVersion": {"major": 1, "minor": 0, "patch": 0}}
        self.s.sendall((json.dumps(hs) + "\n").encode())

    def lua(self, script, ret=True):
        t = next(self.ids)
        msg = {"topic": t, "type": "luascript",
               "payload": {"script": script, "return": ret}}
        self.s.sendall((json.dumps(msg) + "\n").encode())
        if not ret:
            return None
        while True:
            line = self.f.readline()
            if not line:
                raise RuntimeError("connection closed")
            m = json.loads(line)
            if m.get("topic") == t:
                return m.get("payload")

if __name__ == "__main__":
    c = OS()
    for s in sys.argv[1:]:
        print(s, "->", c.lua(s))
