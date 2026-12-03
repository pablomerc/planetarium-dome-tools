"""Minimal TNG API helper. Reads the key from ~/.config/tng/api_key; never prints it."""
import os, json, urllib.request
BASE = "https://www.tng-project.org/api/"
DL = os.path.expanduser("~/data_scratch/tng")
def _key():
    with open(os.path.expanduser("~/.config/tng/api_key")) as f:
        return f.read().strip()
def get(path, fname=None):
    url = path if path.startswith("http") else BASE + path
    req = urllib.request.Request(url, headers={"api-key": _key()})
    with urllib.request.urlopen(req, timeout=600) as r:
        if fname:
            out = os.path.join(DL, fname)
            with open(out + ".part", "wb") as f:
                while True:
                    b = r.read(1 << 20)
                    if not b: break
                    f.write(b)
            os.replace(out + ".part", out)
            return out
        data = r.read()
        return json.loads(data)
if __name__ == "__main__":
    import sys
    print(json.dumps(get(sys.argv[1]), indent=1)[:4000])
