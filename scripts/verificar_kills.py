"""Verifica kills candidatas buscando la medalla "MW4" que aparece con cada kill confirmada.

Uso:
  python scripts/verificar_kills.py VIDEO 02:35 02:56 ...   [--umbral 0.6]

Para cada tiempo busca la medalla entre t-0.2 y t+1.6 s y arma una hoja
(analisis/<video>/verificacion.jpg) con la toma (encuadre vertical) y el puntaje.
"""
import argparse
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from comun import FUENTE_CHICA, RAIZ, a_hms, a_segundos

p = argparse.ArgumentParser()
p.add_argument("video")
p.add_argument("tiempos", nargs="+")
p.add_argument("--umbral", type=float, default=0.6)
a = p.parse_args()

video = Path(a.video).resolve()
tpl = cv2.imread(str(RAIZ / "plantillas" / "gamertag" / "medalla_mw4.png"), cv2.IMREAD_GRAYSCALE)
X, Y, W, H = 850, 900, 400, 160  # zona de la medalla (1920x1080)


def puntaje(t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(max(0, t - 0.2)), "-t", "1.8",
                          "-i", str(video), "-vf", f"fps=5,crop={W}:{H}:{X}:{Y},format=gray",
                          "-f", "rawvideo", "-"], capture_output=True).stdout
    n = len(raw) // (W * H)
    mejor, cuando = 0.0, None
    for i in range(n):
        img = np.frombuffer(raw[i * W * H:(i + 1) * W * H], np.uint8).reshape(H, W)
        s = float(cv2.matchTemplate(img, tpl, cv2.TM_CCOEFF_NORMED).max())
        if s > mejor:
            mejor, cuando = s, round(t - 0.2 + i / 5, 1)
    return mejor, cuando


def toma(t, ruta):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t - 0.6), "-i", str(video),
                    "-frames:v", "1", "-vf", "crop=608:1080:656:0,scale=150:267", str(ruta)])


base = RAIZ / "analisis" / video.stem / "_verif"
base.mkdir(parents=True, exist_ok=True)
f = ImageFont.truetype(FUENTE_CHICA, 14)
cols = 10
filas = (len(a.tiempos) + cols - 1) // cols
hoja = Image.new("RGB", (cols * 154, filas * 305), (20, 20, 20))
d = ImageDraw.Draw(hoja)
for i, ts in enumerate(a.tiempos):
    t = a_segundos(ts)
    s, cuando = puntaje(t)
    ok = s >= a.umbral
    r = base / f"{i:02d}.jpg"
    toma(t, r)
    x, y = (i % cols) * 154, (i // cols) * 305
    hoja.paste(Image.open(r), (x + 2, y + 36))
    d.text((x + 4, y + 2), f"{a_hms(t)}  {'OK' if ok else 'NO'}", font=f,
           fill=(80, 255, 120) if ok else (255, 80, 80))
    d.text((x + 4, y + 18), f"medalla {s:.2f}", font=f, fill=(200, 200, 200))
    print(f"{a_hms(t)}  medalla={s:.2f}  {'OK' if ok else 'NO'}  (en {cuando})")
salida = RAIZ / "analisis" / video.stem / "verificacion.jpg"
hoja.save(salida, quality=88)
print(salida)
