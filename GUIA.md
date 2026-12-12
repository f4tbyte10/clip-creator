# Guía de uso

Tú conversas y decides; el agente hace el trabajo siguiendo `FLUJO.md`. Esta guía explica cómo está armado el ambiente para que sepas qué pasa en cada momento.

## 1. Antes de empezar
1. Instala lo necesario: `INSTALACION.md`.
2. Abre tu agente en la carpeta del proyecto. El agente lee `AGENTS.md` (Claude Code lo hace a través de `CLAUDE.md`).

## 2. Qué decirle al agente

| Quieres… | Le dices… | Qué hace |
|---|---|---|
| empezar por primera vez | "Hola, quiero hacer un video" | revisa el equipo y te hace las preguntas del perfil, una por una |
| un episodio nuevo | "Nuevo episodio de <categoría>: los clips están en <carpeta/USB/link>. Pasó esto: …" | fases 1 → 3 y te entrega el preview |
| cambiar el preview | lo que quieras en palabras normales: "más corto", "empieza en la segunda kill", "acércate a la pieza" | traduce el pedido al guion y te entrega la versión siguiente |
| el video final | "aprobado" (o "dale", "va", "listo") | render en calidad completa + textos para cada red |
| cerrar el episodio | "publicado" (y el link si lo tienes) | marca el estado, actualiza `progreso.yaml`, limpia el preview |
| seguir otro día | "retomo" o "retomo <categoría>" | busca dónde quedaste y sigue desde ahí |
| un tipo de video nuevo | "Ahora quiero hacer <tema>" | agrega la categoría al perfil con unas pocas preguntas |

El agente solo se detiene a esperarte en dos momentos: después de cada preview (tu feedback) y después del video final (tu "publicado"). Cada mensaje suyo empieza con la fase en la que está: `[Fase 3 · Preview] …`.

## 3. El perfil: cómo lo llena el agente
- `perfil.schema.yaml` define todos los campos y **la pregunta exacta** para cada uno.
- La primera vez, el agente recorre el esquema en orden (usuario → cuentas → video → entrada → categorías), hace una pregunta por mensaje y propone un valor por defecto: responde "sí" para aceptarlo o escribe el tuyo.
- Guarda cada respuesta en `perfil.yaml` en cuanto la das. Puedes abrirlo y cambiarlo a mano cuando quieras.
- **Categoría** = un tipo de video (un juego, reparaciones, tutoriales…). Cada una tiene su estructura, encuadre, look, voz, textos en pantalla, cuenta de publicación y su propia lista de revisión.
- Un perfil completo de ejemplo está en `ejemplos/perfil.yaml`.

## 4. Dónde va cada cosa

```
procesador-clips/
├── FLUJO.md · GUIA.md · INSTALACION.md · AGENTS.md · ARQUITECTURA.md
├── perfil.schema.yaml        esquema del perfil (no se toca)
├── perfil.yaml               TU perfil (lo crea el agente; no se sube a git)
├── progreso.yaml             TU registro de series (lo actualiza el agente)
│
├── entrada/                  ENTRADA: tus clips crudos (<categoria>_<AAAAMMDD>_<letra>.mp4)
├── analisis/<video>/         trabajo interno: hojas de contactos, resúmenes, tiras
├── episodios/
│   ├── _plantilla.yaml       plantilla de guion
│   ├── _plantilla_narracion.md
│   ├── _plantilla_publicacion.yaml
│   └── <categoria>/<episodio>/     SALIDA: un episodio
│       ├── guion.yaml        los bloques del video
│       ├── narracion.md      voz en off (si la categoría la usa)
│       ├── preview.mp4       versión rápida para revisar (se borra al cerrar)
│       ├── <episodio>.mp4    ★ VIDEO FINAL para subir
│       ├── publicacion.yaml  ★ textos y hashtags por red + estado
│       └── revision/         versiones (guion_vN.yaml), bitácora (registro.md), hojas jpg
│
├── plantillas/               PNG para detectar cosas en pantalla (avisos, tu gamertag)
├── fuentes/                  (opcional) titulo.ttf y texto.ttf
├── ejemplos/                 episodios llenos con datos de prueba, para ver cómo queda todo
└── scripts/                  descargar.py · analizar.py · armar.py · kills.py
```

- **Entradas** (lo que tú das): los clips (en una carpeta, USB o link) y el contexto en la conversación.
- **Salidas** (lo que recibes): el video final y `publicacion.yaml` dentro de `episodios/<categoria>/<episodio>/`.
- Tus datos y tu material (`perfil.yaml`, `progreso.yaml`, `entrada/`, `analisis/`, `episodios/<categoria>/`) no se suben a git.

## 5. Plantillas y ejemplos
- Para un episodio nuevo, el agente copia las plantillas de `episodios/` y las llena con lo que pide la categoría en tu perfil.
- Si la categoría ya tiene episodios, toma el último como base (mismo formato y estilo). Si es nueva, usa el ejemplo más parecido de `ejemplos/episodios/`:
  - **juego con estructura fija** (desbloqueo → equipar → inspección → gameplay → cierre): `mw4/ep01_arma_oro`
  - **juego con historia libre** (cortes, franja, paneo, fundido): `gta6/ep01_robo_loro`, con su bitácora de feedback v1 → v3
  - **tutorial vertical de teléfono** (pasos con texto en pantalla): `reparaciones/ep01_control_drift`

## 6. Herramientas (el agente las usa; tú no tienes que tocarlas)
| Herramienta | Para qué |
|---|---|
| `scripts/descargar.py URL [--desde --hasta]` | baja un video o un tramo desde un link a `entrada/` |
| `scripts/analizar.py VIDEO [--desde --hasta --cada 0.5] [--frame t]` | hojas de contactos, audio intenso, cambios de escena, avisos |
| `scripts/kills.py VIDEO` | encuentra tus kills en el killfeed (necesita `plantillas/gamertag/<gamertag>.png`) |
| `scripts/armar.py guion.yaml [--rapido]` | arma el video 9:16 (preview o final) |

Siempre se ejecutan con el Python del proyecto: `.venv/bin/python scripts/...` (Windows: `.venv\Scripts\python scripts\...`).
