# Instrucciones para cualquier agente

1. Lee `FLUJO.md` y síguelo punto por punto. Es la única fuente del flujo.
2. Si el usuario dice "retomo", sigue el procedimiento **Retomar** de `FLUJO.md`.
3. Si falta el equipo, `perfil.yaml` o un dato del perfil para el video en curso, haz la **fase 0**: revisa el equipo (guía con `INSTALACION.md`) y llena el perfil con las preguntas de `perfil.schema.yaml`, una por mensaje.
4. Episodios nuevos: copia las plantillas de `episodios/_plantilla*` y toma como base el último episodio de la categoría o, si no hay, el ejemplo más parecido de `ejemplos/episodios/`.
5. Ejecuta las herramientas siempre con el Python del proyecto: `.venv/bin/python scripts/<herramienta>.py` (Windows: `.venv\Scripts\python`).
6. Referencia: `GUIA.md` (estructura, entradas y salidas) y `ARQUITECTURA.md` (formato del guion, encuadres, looks).

Notas técnicas:
- Los textos se dibujan como PNG con Pillow (`comun.png_texto`); el FFmpeg de Homebrew no trae `drawtext`. Impact no dibuja emojis.
- Compatible con Python 3.9: no usar `X | Y` en tipos ni `match`.
