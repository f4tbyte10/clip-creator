"""Descarga un video o clip desde un link (Twitch, YouTube, etc.; usa yt-dlp) a entrada/.

Uso:
  python scripts/descargar.py URL
  python scripts/descargar.py URL --desde 1:20:00 --hasta 1:45:00   # solo un tramo del VOD
  python scripts/descargar.py URL --nombre m4_oro_dia3
"""
import argparse
import subprocess
import sys

from comun import RAIZ, a_hms, a_segundos

p = argparse.ArgumentParser()
p.add_argument("url")
p.add_argument("--desde")
p.add_argument("--hasta")
p.add_argument("--nombre")
p.add_argument("--calidad", default="1080", help="altura máxima (1080, 720...)")
a = p.parse_args()

nombre = a.nombre or "%(upload_date)s_%(id)s"
if a.desde or a.hasta:
    ini = a_hms(a_segundos(a.desde or 0))
    fin = a_hms(a_segundos(a.hasta)) if a.hasta else "inf"
    if not a.nombre:
        nombre += f"_{ini.replace(':', '')}-{fin.replace(':', '')}"

cmd = [sys.executable, "-m", "yt_dlp",
       "-f", f"bv*[height<={a.calidad}]+ba/b[height<={a.calidad}]/b",
       "--merge-output-format", "mp4",
       "-o", str(RAIZ / "entrada" / f"{nombre}.%(ext)s"),
       "--print", "after_move:filepath", "--no-simulate"]
if a.desde or a.hasta:
    cmd += ["--download-sections", f"*{a.desde or '0'}-{a.hasta or 'inf'}",
            "--force-keyframes-at-cuts"]
cmd.append(a.url)
sys.exit(subprocess.call(cmd))
