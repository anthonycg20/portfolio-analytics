"""Lista los proyectos de Vercel con su dominio y estado de proteccion."""

import json
import os
import urllib.request
from pathlib import Path

auth = Path(os.environ["APPDATA"]) / "com.vercel.cli" / "Data" / "auth.json"
tok = json.loads(auth.read_text(encoding="utf-8"))["token"]

req = urllib.request.Request("https://api.vercel.com/v9/projects?limit=100")
req.add_header("Authorization", f"Bearer {tok}")
req.add_header("User-Agent", "opencode")
projects = json.loads(urllib.request.urlopen(req, timeout=60).read().decode())["projects"]

for p in sorted(projects, key=lambda x: x["name"]):
    prot = p.get("ssoProtection")
    print(f"{p['name']:32} id={p['id'][:16]:16} proteccion={'SI' if prot else 'no'} updated={p.get('updatedAt')}")
