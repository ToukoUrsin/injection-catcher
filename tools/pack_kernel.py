"""Write kernels/counts/counts.py: the evaluation body with the arena code of this commit (FILES) and of the
first submitted version v1 (FILES_V1, from git tag v1-submitted) embedded as base64, so the Kaggle kernel needs no internet.
Usage: python3 tools/pack_kernel.py"""
import base64, hashlib, json, os, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
names = ["__init__.py", "instrument.py", "catcher.py"]
def b64(data):
    return base64.b64encode(data).decode()
cur = {n: b64(open(os.path.join(ROOT, "arena", n), "rb").read()) for n in names}
old = {n: b64(subprocess.check_output(["git", "-C", ROOT, "show", "v1-submitted:arena/" + n])) for n in names}
h = hashlib.sha256()
for n in ("instrument.py", "catcher.py"):
    h.update(open(os.path.join(ROOT, "arena", n), "rb").read())
body = open(os.path.join(ROOT, "kernels/counts/body.py")).read()
src = "FILES = " + json.dumps(cur) + "\nFILES_V1 = " + json.dumps(old) + "\nCODE_SHA = " + json.dumps(h.hexdigest()[:12]) + "\n" + body
open(os.path.join(ROOT, "kernels/counts/counts.py"), "w").write(src)
print("packed", h.hexdigest()[:12])
