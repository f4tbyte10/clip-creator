"""Utilidades compartidas: tiempos, ffprobe, hojas de contactos, textos."""
import json
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent


def _fuente(*candidatas):
    """Primera fuente que exista. Para usar otra, poner un .ttf en fuentes/ (titulo.ttf o texto.ttf)."""
    for c in candidatas:
        if Path(c).is_file():
            return str(c)
    raise SystemExit("No encontré una fuente para los textos. Copia un .ttf a fuentes/titulo.ttf "
                     "y fuentes/texto.ttf (ver INSTALACION.md).")


FUENTE = _fuente(
    RAIZ / "fuentes" / "titulo.ttf",
    "/System/Library/Fonts/Supplemental/Impact.ttf",          # macOS
    "C:/Windows/Fonts/impact.ttf",                            # Windows
    "/usr/share/fonts/truetype/msttcorefonts/Impact.ttf",     # Linux (ttf-mscorefonts)
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",   # Linux
)
FUENTE_CHICA = _fuente(
    RAIZ / "fuentes" / "texto.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",      # macOS
    "C:/Windows/Fonts/arialbd.ttf",                           # Windows
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",   # Linux
)


def perfil():
    """perfil.yaml del usuario (esquema: perfil.schema.yaml). {} si no existe."""
    import yaml
    f = RAIZ / "perfil.yaml"
    return yaml.safe_load(f.read_text()) or {} if f.is_file() else {}


def gamertag(categoria=None):
    """Gamertag de la categoría indicada, o el primero que haya en el perfil."""
    cats = perfil().get("categorias") or {}
    if categoria:
        return (cats.get(categoria) or {}).get("gamertag")
    for c in cats.values():
        if (c or {}).get("gamertag"):
            return c["gamertag"]
    return None
ANCHO, ALTO, FPS = 1080, 1920, 60


def a_segundos(t):
    """'1:02:03.5', '04:12', '252', 252 -> segundos (float)."""
    if t is None:
        return None
    if isinstance(t, (int, float)):
        return float(t)
    partes = [float(p) for p in str(t).strip().split(":")]
    s = 0.0
    for p in partes:
        s = s * 60 + p
    return s


def a_hms(s):
    s = max(0.0, float(s))
    h, r = divmod(int(s), 3600)
    m, sec = divmod(r, 60)
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m:02d}:{sec:02d}"


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise RuntimeError(f"Falló: {' '.join(map(str, cmd))}\n{r.stderr[-2000:]}")
    return r


def info(video):
    r = run(["ffprobe", "-v", "error", "-print_format", "json",
             "-show_format", "-show_streams", str(video)])
    d = json.loads(r.stdout)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    num, den = v.get("avg_frame_rate", "30/1").split("/")
    return {
        "duracion": float(d["format"]["duration"]),
        "ancho": int(v["width"]),
        "alto": int(v["height"]),
        "fps": float(num) / float(den or 1) if float(den or 1) else 30.0,
        "audio": any(s["codec_type"] == "audio" for s in d["streams"]),
    }


def hoja_contactos(frames, tiempos, destino, columnas=6, filas=6, titulo=""):
    """Arma hojas de contactos con el timestamp en cada miniatura.
    Devuelve la lista de rutas generadas."""
    destino = Path(destino)
    rutas = []
    por_hoja = columnas * filas
    f_tiempo = ImageFont.truetype(FUENTE_CHICA, 18)
    f_titulo = ImageFont.truetype(FUENTE_CHICA, 22)
    for n in range(math.ceil(len(frames) / por_hoja)):
        lote = list(zip(frames, tiempos))[n * por_hoja:(n + 1) * por_hoja]
        muestra = Image.open(lote[0][0])
        w, h = muestra.size
        cab = 34
        hoja = Image.new("RGB", (columnas * w, filas * h + cab), (20, 20, 20))
        d = ImageDraw.Draw(hoja)
        d.text((8, 6), f"{titulo}  [{a_hms(lote[0][1])} - {a_hms(lote[-1][1])}]",
               font=f_titulo, fill=(255, 220, 0))
        for i, (f, t) in enumerate(lote):
            img = Image.open(f).convert("RGB")
            x, y = (i % columnas) * w, (i // columnas) * h + cab
            hoja.paste(img, (x, y))
            etiqueta = a_hms(t) if t >= 1 or t == 0 else f"{t:.1f}s"
            d.rectangle([x, y, x + 78, y + 24], fill=(0, 0, 0))
            d.text((x + 4, y + 2), etiqueta, font=f_tiempo, fill=(255, 255, 255))
        ruta = destino.parent / f"{destino.stem}_{n + 1:02d}.jpg"
        hoja.save(ruta, quality=85)
        rutas.append(ruta)
    return rutas


def limpiar_texto(texto):
    """Quita emojis (la fuente no los dibuja)."""
    return "".join(c for c in str(texto) if ord(c) <= 0xFFFF and not (0x2600 <= ord(c) <= 0x27BF))


def png_texto(texto, ruta, pos="arriba", tam=110, color=(255, 255, 255),
              fondo=None, ancho=ANCHO, alto=ALTO):
    """PNG transparente del tamaño del video con el texto (contorno negro)."""
    texto = limpiar_texto(texto).strip()
    img = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FUENTE, tam)
    # ajustar líneas al ancho
    lineas, actual = [], ""
    for palabra in texto.split():
        prueba = f"{actual} {palabra}".strip()
        if d.textlength(prueba, font=f) <= ancho * 0.9:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    alto_linea = int(tam * 1.15)
    total = alto_linea * len(lineas)
    y0 = {"arriba": int(alto * 0.12), "centro": (alto - total) // 2,
          "abajo": int(alto * 0.80) - total}.get(pos, int(alto * 0.12))
    for i, linea in enumerate(lineas):
        lw = d.textlength(linea, font=f)
        x, y = (ancho - lw) / 2, y0 + i * alto_linea
        if fondo:
            d.rectangle([x - 24, y - 8, x + lw + 24, y + alto_linea], fill=fondo)
        d.text((x, y), linea, font=f, fill=color,
               stroke_width=max(4, tam // 14), stroke_fill=(0, 0, 0))
    img.save(ruta)
    return ruta
