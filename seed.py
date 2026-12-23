import urllib.request, hashlib, zipfile, io
from pathlib import Path

archive = urllib.request.urlopen(
    "https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832421911-twiggy_genie_v1.zip",
    timeout=45,
).read()
if (
    hashlib.sha256(archive).hexdigest()
    != "c05d33d4d9099778d618b759b38c6c995690047e83b50cb12ba56ad35ce5c68f"
):
    raise RuntimeError("Dataset changed, inspect before seeding")
zipfile.ZipFile(io.BytesIO(archive)).extractall(Path("data"))
import core

print(len(core.restaurants), len(core.dishes))
