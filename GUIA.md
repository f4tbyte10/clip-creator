# Guía de uso

Tú conversas y decides; el agente hace el trabajo siguiendo `FLUJO.md`. Esta guía explica cómo está armado el ambiente para que sepas qué pasa en cada momento.

## 1. Antes de empezar
1. Instala lo necesario: `INSTALACION.md`.
2. Abre tu agente en la carpeta del proyecto. Lee `AGENTS.md` (Claude Code lo hace a través de `CLAUDE.md`) y empieza solo.

## 2. Cómo avanza el proceso

No hay comandos que aprender: abres el agente y **él dirige**. Al empezar mira en qué punto quedó todo y te dice dónde está; luego te pide lo que necesita, una cosa a la vez. Cada mensaje suyo empieza con la fase: `[Fase 3 · Preview] …`.

| Fase | Qué te pide el agente | Qué hace y qué te entrega |
|---|---|---|
| 0 · Equipo y perfil | solo la primera vez o con un tipo de video nuevo: tus datos, pregunta por pregunta | revisa que el equipo funcione y crea o completa tu `perfil.yaml` |
| Retomar | nada; si hay varios episodios a medias, cuál sigues | te dice en qué episodio y fase quedaste, y sigue |
| 1 · Entrada | la categoría, dónde están los clips y qué pasó (qué mostrar y qué no) | copia los clips a `entrada/` y comprueba que estén completos |
| 2 · Proceso | nada | analiza los clips, encuentra los momentos y escribe el guion |
| 3 · Preview | nada | arma una versión rápida, la revisa y te la entrega con la lista de cortes |
| 4 · Feedback ⏸ | qué cambiar, en palabras normales, o "aprobado" | aplica tus cambios y te entrega la versión siguiente |
| 5 · Render final | nada | video en calidad completa + títulos, descripción y hashtags por red |
| 6 · Cierre ⏸ | que le avises cuando publiques | marca el episodio como publicado y deja todo listo para el siguiente |

Solo te espera en dos momentos (⏸): tu opinión sobre el preview y tu aviso de que ya publicaste. Lo demás lo hace solo.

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
