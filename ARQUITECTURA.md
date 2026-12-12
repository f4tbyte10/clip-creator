# Arquitectura (referencia técnica)

El paso a paso está en **`FLUJO.md`**; esto explica cómo funcionan las herramientas por dentro.
**Principio:** el usuario dirige en lenguaje natural y el agente ejecuta. Las herramientas proponen; el usuario decide.

```mermaid
flowchart LR
    P[perfil.yaml] --> A
    A[Clips<br/>USB · carpeta · link] --> B[Entrada<br/>entrada/]
    B --> C[Proceso<br/>analisis/ + guion.yaml]
    C --> D[Preview<br/>--rapido]
    D --> E{{Feedback}}
    E -->|cambios| C
    E -->|aprobado| F[Render final<br/>+ publicacion.yaml]
    F --> G[Publicación manual]
    G --> H[progreso.yaml]
```

| Fase | Herramienta | Tecnología |
|---|---|---|
| Entrada | `scripts/descargar.py` (links) · copia + `cmp` (archivos) | yt-dlp |
| Proceso | `scripts/analizar.py`, `scripts/kills.py` | FFmpeg, OpenCV, NumPy |
| Guion | `guion.yaml` desde `episodios/_plantilla.yaml` | PyYAML |
| Preview / final | `scripts/armar.py [--rapido]` | FFmpeg + Pillow |
| Publicación | manual en cada app | — |

---

## Fuentes de clips

| Fuente | Calidad | Notas |
|---|---|---|
| Captura nativa de la consola (PS5 "Guardar juego reciente", Xbox "Grabar lo que pasó") | la mejor | Es el marcador manual: se guarda justo después del momento. |
| Grabación del teléfono (tutoriales, reparaciones) | buena | Suele venir en vertical y más alargada que 9:16: `encuadre: vertical_nativo`. |
| VOD o clip de una plataforma de streaming | buena (recomprimida) | `descargar.py URL --desde --hasta` baja solo el tramo. Los VOD caducan: bajarlos pronto. |
| Capturadora + OBS | la mejor + control total | Opcional. |

Si el usuario recuerda la hora del momento, el agente analiza solo ±60 s alrededor (`--desde/--hasta --cada 0.5`) en lugar del video completo.

## Análisis

Objetivo: que nadie tenga que ver el video completo. Salida en `analisis/<video>/`.

| Señal | Técnica | Estado |
|---|---|---|
| Vista general | hojas de contactos con tiempos (`hoja_XX.jpg`) | ✅ |
| Zonas intensas | volumen por ventana de 0.5 s | ✅ |
| Cambios de escena | diferencia de histogramas (OpenCV) | ✅ |
| Avisos en pantalla | *template matching* con cualquier PNG de `plantillas/` | ✅ |
| Kills del jugador | forma del gamertag en el killfeed (`kills.py`, plantilla `plantillas/gamertag/<gamertag>.png`) | ✅ calibrado para MW4 |
| Rachas | kills agrupadas sin morir | ✅ en `kills.py` |

- `analizar.py VIDEO`: vista general (`resumen.txt`, `resumen.json`, hojas).
- `analizar.py VIDEO --desde 2:30 --hasta 3:10 --cada 0.5`: zoom fino para fijar tiempos.
- `analizar.py VIDEO --frame 4:12`: un fotograma a resolución completa (para recortar plantillas).

Plantillas: recortar el PNG de un fotograma a resolución completa y guardarlo en `plantillas/`. Usar la misma resolución de origen que los clips.

## Guion

Un `guion.yaml` por episodio: una lista de bloques que se encadenan. Cada bloque toma un tramo de un clip (`clip`, `desde`, `hasta`) o es una tarjeta sin clip (`duracion`). Los campos están comentados en `episodios/_plantilla.yaml`; hay ejemplos llenos en `ejemplos/episodios/`.

**Encuadres** (de 16:9 o vertical a 9:16):

| Valor | Qué hace |
|---|---|
| `pantalla_completa` / `centro` / `izquierda` / `derecha` / `0.0-1.0` | recorte vertical del video horizontal en esa posición |
| `paneo: [[t, x], ...]` | el recorte se desliza siguiendo la acción |
| `franja` / `marco` | el video en una franja central sobre el mismo video difuminado (`alto_marco`) |
| `vertical_nativo` | clip vertical: se ajusta a 9:16 recortando arriba/abajo si es más alargado |
| `zoom: {x, y, factor}` | acercamiento a un punto |
| `fondo_blur` | el cuadro completo sobre fondo desenfocado (menús) |

**Looks** de color: `LOOKS` en `scripts/armar.py` (`rylo`, `rylo_suave`, `muestra`, `ninguno`) o una cadena de filtros FFmpeg.

## Render

- **Preview** (`--rapido`): 540x960, 30 fps, calidad mínima, para revisar estructura y tiempos rápido.
- **Final**: 1080x1920, 60 fps, CRF 16, perfil High (lo que mejor aceptan TikTok y Reels).
- Los textos se dibujan como PNG con Pillow (el FFmpeg de Homebrew no trae `drawtext`). Fuentes: `fuentes/titulo.ttf` y `fuentes/texto.ttf` si existen; si no, Impact/Arial del sistema o DejaVu en Linux. Impact no dibuja emojis.
- Cada render genera una hoja de revisión en `revision/` que el agente mira antes de entregar.

## Publicación

Manual, desde cada app (ahí se elige la música). Los subidores automáticos que usan las cookies de la sesión van contra los términos de TikTok y ponen en riesgo la cuenta: no se usan.
