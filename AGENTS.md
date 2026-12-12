# Instrucciones para cualquier agente

1. Lee `FLUJO.md` y síguelo punto por punto. Es la única fuente del flujo.
2. **Tú diriges.** Al abrir la sesión, sin esperar orden: fase 0 si falta el equipo o el perfil (guía con `INSTALACION.md` y las preguntas de `perfil.schema.yaml`, una por mensaje); luego **Retomar** si hay un episodio sin terminar; si no, la primera pregunta de la fase 1.
3. En cada fase pide tú lo que necesitas (FLUJO.md dice qué); el usuario no tiene que saber qué decir.
4. Episodios nuevos: copia las plantillas de `episodios/_plantilla*` y toma como base el último episodio de la categoría o, si no hay, el ejemplo más parecido de `ejemplos/episodios/`.
5. Ejecuta las herramientas siempre con el Python del proyecto: `.venv/bin/python scripts/<herramienta>.py` (Windows: `.venv\Scripts\python`).
6. Referencia: `GUIA.md` (estructura, entradas y salidas) y `ARQUITECTURA.md` (formato del guion, encuadres, looks).

Notas técnicas:
- Los textos se dibujan como PNG con Pillow (`comun.png_texto`); el FFmpeg de Homebrew no trae `drawtext`. Impact no dibuja emojis.
- Compatible con Python 3.9: no usar `X | Y` en tipos ni `match`.
