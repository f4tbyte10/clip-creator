"""Analiza un video para encontrar momentos.

Genera en analisis/<video>/:
  hoja_XX.jpg    hojas de contactos con timestamps
  resumen.txt    zonas de audio intenso, cambios de escena, avisos detectados
  resumen.json   lo mismo en datos

Uso:
  python scripts/analizar.py entrada/partida.mp4                    # vista general
  python scripts/analizar.py entrada/partida.mp4 --desde 2:30 --hasta 3:10 --cada 0.5   # zoom fino
  python scripts/analizar.py entrada/partida.mp4 --frame 4:12       # un fotograma a resolución completa

Plantillas: cualquier PNG en plantillas/ (p. ej. aviso_camo.png, recortado de un
fotograma a resolución completa) se busca con template matching.
"""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np

from comun import RAIZ, a_hms, a_segundos, hoja_contactos, info, run

p = argparse.ArgumentParser()
p.add_argument("video")
p.add_argument("--desde")
p.add_argument("--hasta")
p.add_argument("--cada", type=float, help="segundos entre miniaturas (auto si se omite)")
p.add_argument("--frame", help="exportar un fotograma completo en este tiempo")
p.add_argument("--umbral", type=float, default=0.72, help="umbral de template matching")
a = p.parse_args()

video = Path(a.video).resolve()
meta = info(video)
base = RAIZ / "analisis" / video.stem
base.mkdir(parents=True, exist_ok=True)

# --- fotograma suelto -------------------------------------------------------
if a.frame:
    t = a_segundos(a.frame)
    ruta = base / f"frame_{a_hms(t).replace(':', '')}.png"
    run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(video),
         "-frames:v", "1", str(ruta)])
    print(ruta)
    raise SystemExit

ini = a_segundos(a.desde) or 0.0
fin = min(a_segundos(a.hasta) or meta["duracion"], meta["duracion"])
dur = fin - ini
cada = a.cada or (1 if dur <= 120 else 3 if dur <= 600 else 5 if dur <= 1800 else 10)
zoom = a.desde is not None or a.hasta is not None
salida = base / (f"zoom_{a_hms(ini)}-{a_hms(fin)}".replace(":", "") if zoom else "general")
if salida.exists():
    shutil.rmtree(salida)
(salida / "frames").mkdir(parents=True)

print(f"{video.name}: {a_hms(meta['duracion'])} {meta['ancho']}x{meta['alto']} "
      f"@{meta['fps']:.0f}fps | analizando {a_hms(ini)}-{a_hms(fin)} cada {cada}s")

# --- miniaturas -------------------------------------------------------------
run(["ffmpeg", "-y", "-v", "error", "-ss", str(ini), "-to", str(fin), "-i", str(video),
     "-vf", f"fps=1/{cada}:round=down,scale=320:-2", "-q:v", "4",
     str(salida / "frames" / "%05d.jpg")])
frames = sorted((salida / "frames").glob("*.jpg"))
tiempos = [ini + i * cada for i in range(len(frames))]
hojas = hoja_contactos(frames, tiempos, salida / "hoja", titulo=video.stem)

# --- cambios de escena (diferencia de histograma entre miniaturas) ----------
escenas = []
prev = None
for f, t in zip(frames, tiempos):
    img = cv2.imread(str(f))
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    h = cv2.calcHist([hsv], [0, 1], None, [32, 32], [0, 180, 0, 256])
    cv2.normalize(h, h)
    if prev is not None:
        dif = cv2.compareHist(prev, h, cv2.HISTCMP_BHATTACHARYYA)
        if dif > 0.45:
            escenas.append({"t": round(t, 1), "cambio": round(float(dif), 2)})
    prev = h

# --- audio: volumen por segundo -> zonas intensas ---------------------------
zonas = []
if meta["audio"]:
    sr = 8000
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ini), "-to", str(fin),
                          "-i", str(video), "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                         capture_output=True).stdout
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
    paso = sr // 2  # ventanas de 0.5 s
    n = len(audio) // paso
    if n:
        rms = np.sqrt(np.mean(audio[:n * paso].reshape(n, paso) ** 2, axis=1) + 1e-9)
        db = 20 * np.log10(rms)
        umbral = np.percentile(db, 85)
        activo = db >= umbral
        i = 0
        while i < n:
            if activo[i]:
                j = i
                # unir huecos de hasta 3 s (6 ventanas)
                while j + 1 < n and (activo[j + 1] or activo[j + 1:j + 7].any()):
                    j += 1
                if (j - i + 1) * 0.5 >= 3:
                    zonas.append({"desde": round(ini + i * 0.5, 1),
                                  "hasta": round(ini + (j + 1) * 0.5, 1),
                                  "intensidad": round(float(db[i:j + 1].mean() - np.median(db)), 1)})
                i = j + 1
            else:
                i += 1
        zonas.sort(key=lambda z: -z["intensidad"] * (z["hasta"] - z["desde"]) ** 0.5)
        zonas = zonas[:12]

# --- plantillas (aviso de camo, medallas...) --------------------------------
avisos = []
plantillas = sorted((RAIZ / "plantillas").glob("*.png"))
if plantillas:
    esc = 640 / meta["ancho"]
    tpls = []
    for pth in plantillas:
        t_img = cv2.imread(str(pth), cv2.IMREAD_GRAYSCALE)
        t_img = cv2.resize(t_img, None, fx=esc, fy=esc, interpolation=cv2.INTER_AREA)
        tpls.append((pth.stem, t_img))
    h640 = int(round(meta["alto"] * esc / 2) * 2)
    paso_t = 0.5 if dur <= 1800 else 1.0
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(ini), "-to", str(fin),
                             "-i", str(video), "-vf", f"fps={1 / paso_t},scale=640:{h640},format=gray",
                             "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    k = 0
    tam = 640 * h640
    while True:
        buf = proc.stdout.read(tam)
        if len(buf) < tam:
            break
        img = np.frombuffer(buf, np.uint8).reshape(h640, 640)
        t = ini + k * paso_t
        for nombre, tpl in tpls:
            if tpl.shape[0] > img.shape[0] or tpl.shape[1] > img.shape[1]:
                continue
            score = float(cv2.matchTemplate(img, tpl, cv2.TM_CCOEFF_NORMED).max())
            if score >= a.umbral:
                if avisos and avisos[-1]["plantilla"] == nombre and t - avisos[-1]["hasta"] <= 3:
                    avisos[-1]["hasta"] = round(t, 1)
                    avisos[-1]["score"] = max(avisos[-1]["score"], round(score, 2))
                else:
                    avisos.append({"plantilla": nombre, "desde": round(t, 1),
                                   "hasta": round(t, 1), "score": round(score, 2)})
        k += 1
    proc.wait()

# --- resumen ----------------------------------------------------------------
res = {"video": str(video), "meta": meta, "rango": [ini, fin], "cada": cada,
       "hojas": [str(h) for h in hojas], "zonas_audio": zonas,
       "escenas": escenas, "avisos": avisos}
(salida / "resumen.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
lineas = [f"VIDEO: {video.name}  ({a_hms(meta['duracion'])}, {meta['ancho']}x{meta['alto']})",
          f"RANGO: {a_hms(ini)} - {a_hms(fin)}  cada {cada}s", "",
          "HOJAS:"] + [f"  {h}" for h in hojas] + ["", "ZONAS DE AUDIO INTENSO (mejores primero):"]
lineas += [f"  {a_hms(z['desde'])} - {a_hms(z['hasta'])}  (+{z['intensidad']} dB)" for z in zonas] or ["  (ninguna)"]
lineas += ["", "CAMBIOS DE ESCENA:"]
lineas += [f"  {a_hms(e['t'])}  ({e['cambio']})" for e in escenas[:40]] or ["  (ninguno)"]
lineas += ["", "AVISOS DETECTADOS (plantillas):"]
lineas += [f"  {v['plantilla']}: {a_hms(v['desde'])} - {a_hms(v['hasta'])}  score {v['score']}"
           for v in avisos] or ["  (ninguno" + (")" if plantillas else " - no hay plantillas en plantillas/)")]
(salida / "resumen.txt").write_text("\n".join(lineas))
print("\n".join(lineas))
