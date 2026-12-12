"""Detecta kills y muertes del jugador (gamertag de perfil.yaml) leyendo el killfeed.

MW4 dibuja el nombre del jugador local en amarillo. Se busca la FORMA del nombre
(plantilla plantillas/gamertag/<gamertag>.png sobre una máscara de color amarillo),
así los fondos amarillos no generan falsos positivos.
  - nombre en la columna izquierda (atacante) -> kill
  - nombre en la columna derecha (víctima)    -> muerte

Uso:
  python scripts/kills.py entrada/partida.mp4 [--desde 49:00 --hasta 60:00] [--umbral 0.55] [--gamertag X | --categoria mw4]

La plantilla se recorta de un fotograma con tu nombre en el killfeed (analizar.py --frame)
y se guarda como plantillas/gamertag/<gamertag>.png.

Salida: analisis/<video>/kills.json + resumen (multikills, rachas sin morir, mejores tramos).
"""
import argparse
import json
import subprocess
from collections import deque
from pathlib import Path

import cv2
import numpy as np

from comun import RAIZ, a_hms, a_segundos, gamertag, info

p = argparse.ArgumentParser()
p.add_argument("video")
p.add_argument("--desde")
p.add_argument("--hasta")
p.add_argument("--fps", type=float, default=4)
p.add_argument("--umbral", type=float, default=0.55, help="umbral columna atacante")
p.add_argument("--umbral-victima", type=float, default=0.30,
               help="más bajo: la pantalla de muerte tiñe de rojo el killfeed")
p.add_argument("--ventana", type=float, default=45)
p.add_argument("--debug", action="store_true", help="imprime cada coincidencia")
p.add_argument("--gamertag", help="por defecto, el de perfil.yaml")
p.add_argument("--categoria", help="categoría de perfil.yaml de donde tomar el gamertag")
a = p.parse_args()

video = Path(a.video).resolve()
m = info(video)
ini = a_segundos(a.desde) or 0.0
fin = min(a_segundos(a.hasta) or m["duracion"], m["duracion"])

# Región del killfeed en coordenadas 1920x1080 (se reescala si el video es otro tamaño)
X0, Y0, X1, Y1 = 20, 440, 600, 720
COL_VICTIMA = 200  # x (absoluta) a partir de la cual el nombre es víctima
W, H = X1 - X0, Y1 - Y0
ew, eh = m["ancho"] / 1920, m["alto"] / 1080
crop = f"crop={int(W * ew)}:{int(H * eh)}:{int(X0 * ew)}:{int(Y0 * eh)},scale={W}:{H}"


def mascara(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    return cv2.inRange(hsv, (17, 70, 120), (33, 255, 255))


tag = a.gamertag or gamertag(a.categoria)
if not tag:
    raise SystemExit("Falta el gamertag: ponlo en perfil.yaml (categorías de tipo juego) o usa --gamertag.")
ruta_tpl = RAIZ / "plantillas" / "gamertag" / f"{tag}.png"
if not ruta_tpl.is_file():
    raise SystemExit(f"Falta la plantilla {ruta_tpl.relative_to(RAIZ)}: recórtala de un fotograma con tu nombre en el killfeed.")
tpl = mascara(cv2.imread(str(ruta_tpl)))
th, tw = tpl.shape
DENS_TPL = (tpl > 0).mean()  # fracción de píxeles amarillos en las letras


def buscar(img):
    """Devuelve (n_atacante, n_victima) en este fotograma."""
    mk = mascara(img)
    if mk.sum() == 0:
        return 0, 0
    res = cv2.matchTemplate(mk, tpl, cv2.TM_CCOEFF_NORMED)
    res = np.nan_to_num(res)
    atk = vic = 0
    fondo_amarillo = (mk > 0).mean() > 0.015  # escena con superficies amarillas
    while True:
        _, mx, _, (x, y) = cv2.minMaxLoc(res)
        if mx < min(a.umbral, a.umbral_victima):
            break
        # descartar superficies amarillas (persianas, paredes): demasiado "llenas" para ser texto
        if (mk[y:y + th, x:x + tw] > 0).mean() > DENS_TPL * 1.8:
            res[max(0, y - th // 2):y + th // 2 + 1, max(0, x - tw):x + tw + 1] = 0
            continue
        if X0 + x < COL_VICTIMA:
            if mx >= a.umbral:
                atk += 1
        elif mx >= a.umbral_victima and not fondo_amarillo:
            vic += 1
        if a.debug:
            print(f"    match {mx:.2f} en x={X0 + x} y={Y0 + y}")
        res[max(0, y - th // 2):y + th // 2 + 1, max(0, x - tw):x + tw + 1] = 0
    return atk, vic


proc = subprocess.Popen(
    ["ffmpeg", "-v", "error", "-ss", str(ini), "-to", str(fin), "-i", str(video),
     "-vf", f"fps={a.fps},{crop}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
    stdout=subprocess.PIPE)

kills, muertes = [], []
mem = int(2.5 * a.fps)  # memoria anti-parpadeo
hist_a = deque([0] * mem, maxlen=mem)
seguidos_v, ultima_muerte = 0, -999.0
k, tam = 0, W * H * 3
while True:
    buf = proc.stdout.read(tam)
    if len(buf) < tam:
        break
    na, nv = buscar(np.frombuffer(buf, np.uint8).reshape(H, W, 3))
    t = round(ini + k / a.fps, 2)
    if a.debug and (na or nv):
        print(f"  {a_hms(t)} ({t}) atk={na} vic={nv}")
    if na > max(hist_a):
        kills += [t] * (na - max(hist_a))
    # muerte: nombre en columna víctima >= 0.75 s seguidos, y no repetida en 5 s
    seguidos_v = seguidos_v + 1 if nv else 0
    if seguidos_v == max(2, int(0.75 * a.fps)) and t - ultima_muerte > 5:
        muertes.append(round(t - 0.75, 2))
        ultima_muerte = t
    hist_a.append(na)
    k += 1
proc.wait()

# multikills: kills separadas por <= 4 s
multis, grupo = [], []
for t in kills:
    if grupo and t - grupo[-1] > 4:
        if len(grupo) >= 2:
            multis.append(grupo)
        grupo = []
    grupo.append(t)
if len(grupo) >= 2:
    multis.append(grupo)

# rachas: kills entre muertes
rachas, actual = [], []
eventos = sorted([(t, "k") for t in kills] + [(t, "m") for t in muertes])
for t, tipo in eventos:
    if tipo == "k":
        actual.append(t)
    else:
        if len(actual) >= 3:
            rachas.append(actual)
        actual = []
if len(actual) >= 3:
    rachas.append(actual)
rachas.sort(key=lambda r: -len(r))

# tramos con más kills (ventana deslizante, sin solaparse)
cand = sorted(((len([x for x in kills if t <= x <= t + a.ventana]), t,
                max(x for x in kills if t <= x <= t + a.ventana)) for t in kills),
              key=lambda c: -c[0])
mejores = []
for n, d, h in cand:
    if n >= 3 and all(h < md or d > mh for _, md, mh in mejores):
        mejores.append((n, d, h))
    if len(mejores) == 8:
        break

base = RAIZ / "analisis" / video.stem
base.mkdir(parents=True, exist_ok=True)
sufijo = f"_{a_hms(ini)}-{a_hms(fin)}".replace(":", "") if (a.desde or a.hasta) else ""
(base / f"kills{sufijo}.json").write_text(json.dumps(
    {"rango": [ini, fin], "kills": kills, "muertes": muertes, "multikills": multis,
     "rachas": rachas,
     "mejores_tramos": [{"kills": n, "desde": d, "hasta": h} for n, d, h in mejores]}, indent=2))

print(f"{video.name} {a_hms(ini)}-{a_hms(fin)}: {len(kills)} kills, {len(muertes)} muertes")
print("KILLS:  ", " ".join(a_hms(t) for t in kills))
print("MUERTES:", " ".join(a_hms(t) for t in muertes))
print("\nMULTIKILLS (<=4 s entre kills):")
for g in multis:
    print(f"  x{len(g)}  {a_hms(g[0])} - {a_hms(g[-1])}")
print("\nRACHAS SIN MORIR (>=3):")
for r in rachas[:8]:
    print(f"  {len(r)} kills  {a_hms(r[0])} - {a_hms(r[-1])}")
print(f"\nMEJORES TRAMOS ({a.ventana:.0f} s):")
for n, d, h in mejores:
    print(f"  {n} kills  {a_hms(d)} - {a_hms(h)}")
