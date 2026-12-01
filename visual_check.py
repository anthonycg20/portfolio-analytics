"""Arranca el backend local, captura las tres pestanas y cierra el servidor."""

import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

PROYECTO = Path(__file__).resolve().parent
PUERTO = 8012
BASE = f"http://127.0.0.1:{PUERTO}"
NODE = r"C:\Program Files\nodejs\node.exe"
SNAP = Path(os.environ["TEMP"]) / "pwsnap" / "snap.js"


def esperar_servidor(limite=120):
    inicio = time.time()
    while time.time() - inicio < limite:
        try:
            with urllib.request.urlopen(BASE + "/", timeout=3) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(1.5)
    return False


def main():
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "analytics:app", "--app-dir", "api", "--port", str(PUERTO)],
        cwd=str(PROYECTO),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        if not esperar_servidor():
            print("El servidor no arranco")
            return 1
        print(f"servidor listo en {BASE}")
        env = dict(os.environ, BASE_URL=BASE)
        return subprocess.call([NODE, str(SNAP)], cwd=str(SNAP.parent), env=env)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
