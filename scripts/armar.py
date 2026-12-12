"""Arma un video vertical 9:16 a partir de un guion YAML de episodios/.

Uso:
  python scripts/armar.py episodios/mw4/ep03_m4_oro/guion.yaml
  python scripts/armar.py episodios/mw4/ep03_m4_oro/guion.yaml --rapido    # preview en baja calidad

Formato del YAML: ver episodios/_plantilla.yaml
"""
import argparse
import shutil
import tempfile
from pathlib import Path

import yaml

from comun import (ALTO, ANCHO, FPS, RAIZ, a_segundos, hoja_contactos, info,
                   png_texto, run)

p = argparse.ArgumentParser()
p.add_argument("guion")
p.add_argument("--rapido", action="store_true")
a = p.parse_args()
# preview = calidad mínima para revisar estructura y tiempos rápido: 540x960 a 30 fps
# (1/8 de los píxeles por segundo). El render final (sin --rapido) va en 1080x1920 a 60 fps.
ESC = 1.0
if a.rapido:
    ESC = 0.5
    ANCHO, ALTO, FPS = 540, 960, 30

guion_path = Path(a.guion).resolve()
g = yaml.safe_load(guion_path.read_text())
# Cada episodio vive en su carpeta: episodios/<epNN_arma_camo>/guion.yaml
# Todo lo que genera (preview, final, revisión) se guarda en esa misma carpeta.
carpeta = guion_path.parent
slug = carpeta.name if guion_path.stem == "guion" else guion_path.stem
tmp = Path(tempfile.mkdtemp(prefix=f"armar_{slug}_"))
# final: CRF 16 + preset slow + perfil High (lo que mejor acepta TikTok) + escalado lanczos
calidad = (["-preset", "ultrafast", "-crf", "30"] if a.rapido else
           ["-preset", "slow", "-crf", "16", "-profile:v", "high", "-pix_fmt", "yuv420p"])
sws = "" if a.rapido else "sws_flags=lanczos+accurate_rnd;"
COLORES = {"blanco": (255, 255, 255), "amarillo": (255, 214, 0), "oro": (255, 190, 40),
           "rojo": (255, 60, 60), "verde": (80, 255, 120), "azul": (80, 200, 255),
           "morado": (190, 120, 255)}


# Looks de color/nitidez (look: en el guion, global; un bloque puede poner look: ninguno).
# Calibrados contra referencias/rylo_*/ (negros profundos, saturado, toque frío, nítido).
# hqdn3d primero: quita ruido de compresión del VOD para que el unsharp no lo resalte.
LOOKS = {
    "rylo": ("hqdn3d=1.5:1.5:3:3,colorlevels=rimin=0.15:gimin=0.15:bimin=0.15,"
             "eq=contrast=1.10:saturation=1.75:gamma=0.95,colorbalance=rs=-0.05:bs=0.08:bm=0.05,"
             "unsharp=13:13:0.45:5:5:0,unsharp=5:5:1.2:5:5:0"),
    "rylo_suave": ("hqdn3d=1.5:1.5:3:3,colorlevels=rimin=0.10:gimin=0.10:bimin=0.10,"
                   "eq=contrast=1.06:saturation=1.45:gamma=0.97,colorbalance=rs=-0.03:bs=0.05:bm=0.03,"
                   "unsharp=13:13:0.30:5:5:0,unsharp=5:5:0.9:5:5:0"),
    # nostalgia (calibrado con referencias/muestra_wz): cálido, contraste medio, saturado, nítido
    # v2 (2026-11-19, pedido "más brillante como la muestra"): medido con signalstats sobre la
    # franja de juego -> brillo medio ~100, sombras ~40, altas ~170, igual que la muestra.
    "nostalgia": ("hqdn3d=1.5:1.5:3:3,eq=contrast=1.40:brightness=0.09:saturation=1.50:gamma=1.15,"
                  "colorbalance=rs=0.02:bs=-0.03:rm=0.03:bm=-0.04:rh=0.04:bh=-0.05,"
                  "unsharp=13:13:0.45:5:5:0,unsharp=5:5:1.0:5:5:0"),
    # muestra (2026-11-19, deducido de referencias/muestra_wz/muestra.mp4): la muestra no es más
    # brillante ni más saturada en promedio; lo que la hace llamativa es la CLARIDAD (contraste
    # local tipo HDR: luma + (luma - desenfoque sigma 22) * 0.75), altas protegidas (cielos con
    # detalle, YHIGH ~171), sombras abiertas (YLOW ~46) y un tono algo más frío/turquesa.
    # Usa split/blend con etiquetas [lk*]: funciona dentro del filter_complex de cada segmento.
    "muestra": ("hqdn3d=1.5:1.5:3:3,format=yuv444p,split[lk1][lk2];[lk2]gblur=sigma=22[lk3];"
                "[lk1][lk3]blend=c0_expr='clip(A+(A-B)*0.75,0,255)':c1_expr='A':c2_expr='A',"
                "curves=all='0/0.04 0.25/0.23 0.5/0.52 0.8/0.82 1/0.94',"
                "eq=contrast=1.10:saturation=1.38:gamma=1.03,vibrance=intensity=0.25,"
                "colorbalance=rs=-0.02:bs=0.05:rh=0.02:bh=0.01,unsharp=7:7:0.9:5:5:0,format=yuv420p"),
    "nostalgia_v1": ("hqdn3d=1.5:1.5:3:3,eq=contrast=1.10:saturation=1.40:gamma=0.97,"
                  "colorbalance=rs=0.02:bs=-0.03:rm=0.03:bm=-0.04:rh=0.04:bh=-0.05,"
                  "unsharp=13:13:0.40:5:5:0,unsharp=5:5:1.0:5:5:0"),
}


def filtro_look(b):
    nombre = b.get("look", g.get("look"))
    if not nombre or nombre == "ninguno":
        return ""
    return "," + LOOKS.get(nombre, nombre)  # nombre de LOOKS o cadena de filtros FFmpeg


def ruta(r):
    r = Path(r)
    return r if r.is_absolute() else RAIZ / r


def cadena_atempo(v):
    filtros = []
    while v > 2.0:
        filtros.append("atempo=2.0"); v /= 2.0
    while v < 0.5:
        filtros.append("atempo=0.5"); v /= 0.5
    filtros.append(f"atempo={v:.4f}")
    return ",".join(filtros)


def par(x):
    return int(x) // 2 * 2


# nombres del perfil (perfil.schema.yaml) -> modos de armar.py
ENCUADRES = {"pantalla_completa": "centro", "franja": "marco", "vertical_nativo": "centro"}


def filtro_encuadre(b, m):
    """Devuelve la cadena de video que lleva el clip a 1080x1920."""
    W, H = m["ancho"], m["alto"]
    modo = ENCUADRES.get(b.get("encuadre", "centro"), b.get("encuadre", "centro"))
    if modo == "fondo_blur":
        # recorte: [x0, y0, x1, y1] (0-1) zona de la fuente que se muestra completa a todo el ancho
        rc = b.get("recorte")
        fg = ""
        if rc:
            x0, y0, x1, y1 = [float(v) for v in rc]
            fg = f"crop={par((x1 - x0) * W)}:{par((y1 - y0) * H)}:{par(x0 * W)}:{par(y0 * H)},"
        return (f"split[f][b];[b]scale=-2:{ALTO},crop={ANCHO}:{ALTO},boxblur=25:3,"
                f"eq=brightness=-0.08[bg];[f]{fg}scale={par(ANCHO * float(b.get('ancho_fg', 1.0)))}:-2[fg];"
                f"[bg][fg]overlay=(W-w)/2:(H-h)/2")
    if modo == "zoom":
        z = b.get("zoom", {})
        fac = float(z.get("factor", 2))
        ch = par(H / fac)
        cw = par(ch * 9 / 16)
        if cw > W:
            cw = par(W); ch = par(cw * 16 / 9)
        cx, cy = float(z.get("x", 0.5)) * W, float(z.get("y", 0.5)) * H
        x = par(min(max(cx - cw / 2, 0), W - cw))
        y = par(min(max(cy - ch / 2, 0), H - ch))
        return f"crop={cw}:{ch}:{x}:{y},scale={ANCHO}:{ALTO}"
    # recorte vertical con desplazamiento horizontal
    cw = par(H * 9 / 16)
    if cw > W:
        # la fuente es más alta que 9:16 (p. ej. teléfono en vertical 1080x2340): recorte arriba/abajo
        ch = par(W * 16 / 9)
        return f"crop={par(W)}:{ch}:0:{par((H - ch) / 2)},scale={ANCHO}:{ALTO}"
    if b.get("paneo"):
        # paneo: [[t, x_centro], ...] -> el encuadre vertical sigue al arma (x relativo a la fuente)
        keys = sorted([float(t), float(xc)] for t, xc in b["paneo"])
        expr = f"{keys[-1][1]}"
        for i in range(len(keys) - 2, -1, -1):
            (t0, v0), (t1, v1) = keys[i], keys[i + 1]
            p = f"((t-{t0})/{t1 - t0})"
            expr = f"if(lt(t,{t1}),{v0}+({v1 - v0})*{p}*{p}*(3-2*{p}),{expr})"
        expr = f"if(lt(t,{keys[0][0]}),{keys[0][1]},{expr})"
        x = f"max(0,min({W - cw},({expr})*{W}-{cw / 2}))"
        return f"crop={cw}:{H}:x='{x}':y=0,scale={ANCHO}:{ALTO}"
    pos = {"centro": 0.5, "izquierda": 0.2, "derecha": 0.8}.get(modo, None)
    if pos is None:
        pos = float(modo)  # permite 0.0 - 1.0
    x = par((W - cw) * pos)
    return f"crop={cw}:{H}:{x}:0,scale={ANCHO}:{ALTO}"


def filtro_marco(b, m, dur):
    """encuadre: marco -> el juego en una franja central más ancha que 9:16 (alto_marco px,
    por defecto 1340) sobre el mismo video difuminado (estilo de referencias/muestra_wz).
    x: centro horizontal del recorte (0-1, defecto 0.5); paneo: [[t, x], ...] lo mueve.
    Los golpes de zoom se aplican solo al juego, no al fondo."""
    W, H = m["ancho"], m["alto"]
    alto = par(float(b.get("alto_marco", g.get("alto_marco", 1340))) * ESC)
    cw = par(H * ANCHO / alto)
    if b.get("paneo"):
        keys = sorted([float(t), float(xc)] for t, xc in b["paneo"])
        expr = f"{keys[-1][1]}"
        for i in range(len(keys) - 2, -1, -1):
            (t0, v0), (t1, v1) = keys[i], keys[i + 1]
            q = f"((t-{t0})/{t1 - t0})"
            expr = f"if(lt(t,{t1}),{v0}+({v1 - v0})*{q}*{q}*(3-2*{q}),{expr})"
        x = f"'max(0,min({W - cw},({expr})*{W}-{cw / 2}))'"
    else:
        x = par(min(max(float(b.get("x", 0.5)) * W - cw / 2, 0), W - cw))
    anim = filtro_animar(b, dur, tam=(ANCHO, alto))
    return (f"split[f][b];[b]scale=-2:{ALTO},crop={ANCHO}:{ALTO},boxblur=30:3,"
            f"eq=brightness=-0.10:saturation=1.2[bg];"
            f"[f]crop={cw}:{H}:x={x}:y=0,scale={ANCHO}:{alto}{anim}[fg];"
            f"[bg][fg]overlay=0:{(ALTO - alto) // 2}")


def filtro_animar(b, dur, tam=None):
    """Zoom animado (ease in-out) sobre el cuadro 1080x1920 ya encuadrado.
    animar: {de: 1.0, a: 1.8, x: 0.6, y: 0.4}
      x, y = punto de destino. Con encuadre fondo_blur se dan en coordenadas
      del video ORIGINAL (0-1) y se convierten solas; si no, en coordenadas del vertical."""
    an = b.get("animar") or {}
    golpes = b.get("golpes") or []
    TW, TH = tam or (ANCHO, ALTO)
    if b.get("camara"):
        return filtro_camara(b)
    if not an and not golpes:
        return ""
    z0, z1 = float(an.get("de", 1.0)), float(an.get("a", 1.0))
    x, y = float(an.get("x", 0.5)), float(an.get("y", 0.5))
    if b.get("encuadre") == "fondo_blur" and not b.get("recorte"):  # franja central de 1080x608
        alto_fg = ANCHO * 9 / 16
        y = (ALTO - alto_fg) / 2 / ALTO + y * alto_fg / ALTO
    p = f"min(it/{dur:.3f},1)"
    e = f"({p})*({p})*(3-2*({p}))"  # smoothstep
    z = f"{z0}+({z1 - z0})*{e}"
    # golpe de zoom en cada kill. Curvas (golpe_curva, en el bloque o global en el guion):
    #   campana: gaussiana simétrica (ep01): entra ~0.4 s antes de la kill y sale igual de rápido
    #   suave:   entra justo en la kill (0.12 s antes, smoothstep) y se suelta lento (exponencial),
    #            así el enemigo se ve completo hasta el impacto
    fuerza = float(b.get("golpe_fuerza", g.get("golpe_fuerza", 0.35)))
    curva = b.get("golpe_curva", g.get("golpe_curva", "campana"))
    for t in golpes:
        t = float(t)
        if curva == "suave":
            sube = float(b.get("golpe_subida", g.get("golpe_subida", 0.2)))
            baja = float(b.get("golpe_bajada", g.get("golpe_bajada", 0.3)))
            a0, a1 = t - 0.12, t - 0.12 + sube
            q = f"((it-{a0:.3f})/{sube})"
            z += (f"+if(lt(it,{a0:.3f}),0,if(lt(it,{a1:.3f}),{fuerza}*{q}*{q}*(3-2*{q}),"
                  f"{fuerza}*exp(-(it-{a1:.3f})/{baja})))")
        else:
            ancho = float(b.get("golpe_ancho", 0.22))
            z += f"+{fuerza}*exp(-pow((it-{t:.3f})/{ancho},2))"
    fx = f"(0.5+({x - 0.5})*{e})"
    fy = f"(0.5+({y - 0.5})*{e})"
    return (f",fps={FPS},scale={TW * 2}:{TH * 2},"
            f"zoompan=z='{z}':x='max(0,min(iw-iw/zoom,{fx}*iw-iw/zoom/2))'"
            f":y='max(0,min(ih-ih/zoom,{fy}*ih-ih/zoom/2))':d=1:s={TW}x{TH}:fps={FPS}")


def filtro_camara(b):
    """Cámara por keyframes: camara: [[t, zoom, x, y], ...] (t en segundos del bloque ya
    acelerado/ralentizado; x, y relativos al video ORIGINAL). Transición suave entre puntos."""
    keys = sorted([float(v) for v in k] for k in b["camara"])
    if b.get("encuadre") == "fondo_blur" and not b.get("recorte"):
        alto_fg = ANCHO * float(b.get("ancho_fg", 1.0)) * 9 / 16
        keys = [[t, z, x, (ALTO - alto_fg) / 2 / ALTO + y * alto_fg / ALTO] for t, z, x, y in keys]

    def interp(idx):
        expr = f"{keys[-1][idx]}"
        for i in range(len(keys) - 2, -1, -1):
            t0, t1 = keys[i][0], keys[i + 1][0]
            v0, v1 = keys[i][idx], keys[i + 1][idx]
            p = f"((it-{t0})/{t1 - t0})"
            seg = f"({v0}+({v1 - v0})*{p}*{p}*(3-2*{p}))"
            expr = f"if(lt(it,{t1}),{seg},{expr})"
        return f"if(lt(it,{keys[0][0]}),{keys[0][idx]},{expr})"

    z, fx, fy = interp(1), interp(2), interp(3)
    return (f",fps={FPS},scale={ANCHO * 2}:{ALTO * 2},"
            f"zoompan=z='{z}':x='max(0,min(iw-iw/zoom,({fx})*iw-iw/zoom/2))'"
            f":y='max(0,min(ih-ih/zoom,({fy})*ih-ih/zoom/2))':d=1:s={ANCHO}x{ALTO}:fps={FPS}")


def textos_bloque(b, i):
    """PNGs de texto para un bloque. Acepta 'texto' simple o lista 'textos'."""
    lista = b.get("textos") or ([{"texto": b["texto"]}] if b.get("texto") else [])
    pngs = []
    for k, t in enumerate(lista):
        if isinstance(t, str):
            t = {"texto": t}
        col = t.get("color", b.get("color", "blanco"))
        col = COLORES.get(col, (255, 255, 255)) if isinstance(col, str) else tuple(col)
        png = png_texto(t["texto"], tmp / f"t{i}_{k}.png",
                        pos=t.get("pos", b.get("texto_pos", "arriba")),
                        tam=int(t.get("tam", 110)), color=col)
        pngs.append((png, t.get("desde"), t.get("hasta")))
    return pngs


banner = None
if g.get("banner"):
    bn = g["banner"] if isinstance(g["banner"], dict) else {"texto": g["banner"]}
    col = COLORES.get(bn.get("color", "amarillo"), (255, 214, 0))
    banner = png_texto(bn["texto"], tmp / "banner.png", pos=bn.get("pos", "abajo"),
                       tam=int(bn.get("tam", 70)), color=col)

def expandir(bloques):
    """tipo: kills -> un sub-bloque por kill (o por grupo si las ventanas se pisan)."""
    out = []
    for b in bloques:
        if b.get("tipo") != "kills":
            out.append(b)
            continue
        antes, despues = float(b.get("antes", 1.3)), float(b.get("despues", 0.45))
        ajuste = float(b.get("ajuste", -0.1))  # el killfeed aparece un poco después del disparo
        ts = sorted(a_segundos(t) + ajuste for t in b["tiempos"])
        grupos = []
        for t in ts:
            if grupos and t - antes <= grupos[-1][-1] + despues:
                grupos[-1].append(t)
            else:
                grupos.append([t])
        for gr in grupos:
            d, h = gr[0] - antes, gr[-1] + despues
            sub = {k: v for k, v in b.items() if k not in ("tiempos", "tipo")}
            sub.update({"tipo": "kill", "desde": d, "hasta": h,
                        "golpes": [t - d for t in gr]})
            sub.setdefault("encuadre", "centro")
            out.append(sub)
    return out


segmentos = []
g["bloques"] = expandir(g["bloques"])
for i, b in enumerate(g["bloques"]):
    seg = tmp / f"seg_{i:03d}.mp4"
    pngs = textos_bloque(b, i)
    vel = float(b.get("velocidad", 1.0))
    vol = float(b.get("volumen", 1.0))
    entradas, fv = [], ""
    if b.get("clip"):
        clip = ruta(b["clip"])
        m = info(clip)
        ini = a_segundos(b.get("desde", 0))
        fin = a_segundos(b.get("hasta")) or m["duracion"]
        congelar = float(b.get("congelar", 0))  # segundos extra con el último cuadro quieto
        dur_out = (fin - ini) / vel + congelar
        entradas += ["-ss", str(ini), "-to", str(fin), "-i", str(clip)]
        tpad = f"tpad=stop_mode=clone:stop_duration={congelar}," if congelar else ""
        # interpolar: true -> cámara lenta fluida (crea cuadros intermedios con minterpolate)
        interp = (f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,"
                  if b.get("interpolar") else "")
        # acelerado: descartar los cuadros sobrantes ANTES de los filtros (marco, look, blur);
        # si no, a x10-x20 se filtran 10-20 veces más cuadros de los que salen.
        drop = f"fps={FPS}," if (vel > 1 or a.rapido) and not b.get("interpolar") else ""
        # ocultar: [{desde, hasta, x, y, w, h}] -> difumina esa zona (coords del video original,
        # tiempos relativos al bloque) para no exponer info (p. ej. códigos en pantalla).
        ocultar = ""
        for k, z in enumerate(b.get("ocultar", [])):
            ocultar += (f"split[oa{k}][ob{k}];[ob{k}]crop={z['w']}:{z['h']}:{z['x']}:{z['y']},"
                        f"boxblur=25:6[oc{k}];[oa{k}][oc{k}]overlay={z['x']}:{z['y']}:"
                        f"enable='between(t,{z['desde']},{z['hasta']})',")
        if ENCUADRES.get(b.get("encuadre"), b.get("encuadre")) == "marco":
            fv = (f"[0:v]setpts=(PTS-STARTPTS)/{vel},{drop}{interp}{tpad}{ocultar}{filtro_marco(b, m, dur_out)}"
                  f"{filtro_look(b)}")
        else:
            fv = (f"[0:v]setpts=(PTS-STARTPTS)/{vel},{drop}{interp}{tpad}{ocultar}{filtro_encuadre(b, m)}"
                  f"{filtro_animar(b, dur_out)}{filtro_look(b)}")
        # fundido_salida: segundos de fundido a negro (video y audio) al final del bloque
        fs = float(b.get("fundido_salida", 0))
        if fs:
            fv += f",fade=t=out:st={max(0.0, dur_out - fs):.3f}:d={fs}"
        if m["audio"]:
            fa = f"[0:a]asetpts=PTS-STARTPTS,{cadena_atempo(vel)},volume={vol}"
            if congelar:
                fa += f",apad=pad_dur={congelar}"
            if fs:
                fa += f",afade=t=out:st={max(0.0, dur_out - fs):.3f}:d={fs}"
        else:
            entradas += ["-f", "lavfi", "-t", str(dur_out), "-i", "anullsrc=r=48000:cl=stereo"]
            fa = "[1:a]anull"
    else:  # tarjeta (sin clip): fondo + texto
        dur_out = float(b.get("duracion", 2.0))
        fondo = b.get("fondo", "0x111111")
        entradas += ["-f", "lavfi", "-i", f"color=c={fondo}:s={ANCHO}x{ALTO}:r={FPS}:d={dur_out}",
                     "-f", "lavfi", "-t", str(dur_out), "-i", "anullsrc=r=48000:cl=stereo"]
        fv = "[0:v]null"
        fa = "[1:a]anull"
    base_idx = len([x for x in entradas if x == "-i"])
    con_banner = banner and not b.get("sin_banner")
    overlays = [(pth, d, h) for pth, d, h in pngs] + ([(banner, None, None)] if con_banner else [])
    for pth, _, _ in overlays:
        entradas += ["-loop", "1", "-t", str(dur_out), "-i", str(pth)]
    fv += "[v0]"
    for k, (_, d, h) in enumerate(overlays):
        en = ""
        if d is not None or h is not None:
            en = f":enable='between(t,{a_segundos(d) or 0},{a_segundos(h) or 99999})'"
        fv += f";[{base_idx + k}:v]scale={ANCHO}:{ALTO}[ov{k}];[v{k}][ov{k}]overlay=0:0{en}[v{k + 1}]"
    fv += f";[v{len(overlays)}]fps={FPS},format=yuv420p,setsar=1[vout]"
    fa += ",aresample=48000,aformat=channel_layouts=stereo[aout]"
    run(["ffmpeg", "-y", "-v", "error", *entradas, "-filter_complex", f"{sws}{fv};{fa}",
         "-map", "[vout]", "-map", "[aout]", "-t", str(dur_out),
         "-c:v", "libx264", *calidad, "-c:a", "aac", "-b:a", "192k", str(seg)])
    segmentos.append(seg)
    print(f"  bloque {i + 1}/{len(g['bloques'])} [{b.get('tipo', '?')}] {dur_out:.1f}s")

lista = tmp / "lista.txt"
lista.write_text("".join(f"file '{s}'\n" for s in segmentos))
unido = tmp / "unido.mp4"
run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lista),
     "-c", "copy", str(unido)])

final = carpeta / ("preview.mp4" if a.rapido else f"{slug}.mp4")
dur_total = info(unido)["duracion"]
if g.get("musica"):
    vj = float(g.get("volumen_juego", 1.0))
    vm = float(g.get("volumen_musica", 0.35))
    fade = max(0.0, dur_total - 1.5)
    run(["ffmpeg", "-y", "-v", "error", "-i", str(unido), "-stream_loop", "-1",
         "-ss", str(a_segundos(g.get("musica_desde", 0))), "-i", str(ruta(g["musica"])),
         "-filter_complex",
         f"[0:a]volume={vj}[a0];[1:a]volume={vm},afade=t=in:d=0.5,"
         f"afade=t=out:st={fade}:d=1.5[a1];[a0][a1]amix=inputs=2:duration=first:normalize=0[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-t", str(dur_total), "-movflags", "+faststart", str(final)])
else:
    run(["ffmpeg", "-y", "-v", "error", "-i", str(unido), "-c", "copy",
         "-movflags", "+faststart", str(final)])

# hoja de contactos del resultado para revisión
rev = tmp / "rev"
rev.mkdir()
cada = 1 if dur_total <= 60 else 2
revdir = carpeta / "revision"
revdir.mkdir(exist_ok=True)
for viejo in revdir.glob(("preview" if a.rapido else "final") + "_*.jpg"):
    viejo.unlink()
run(["ffmpeg", "-y", "-v", "error", "-i", str(final), "-vf", f"fps=1/{cada},scale=180:-2",
     str(rev / "%04d.jpg")])
fr = sorted(rev.glob("*.jpg"))
hojas = hoja_contactos(fr, [i * cada for i in range(len(fr))],
                       revdir / ("preview" if a.rapido else "final"), columnas=10, filas=4,
                       titulo=final.stem)
shutil.rmtree(tmp, ignore_errors=True)
print(f"\nLISTO: {final}  ({dur_total:.1f}s)")
for h in hojas:
    print(f"REVISIÓN: {h}")
