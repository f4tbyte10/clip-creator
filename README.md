# Procesador de clips

Convierte clips (partidas, reparaciones, tutoriales…) en videos verticales 9:16 para TikTok, Reels o Shorts. Un agente de IA (Claude Code, Codex u otro) dirige el proceso: tú solo conversas y decides.

```
equipo y perfil → entrada → proceso → preview → feedback → render final → cierre
```

1. **Instala**: `INSTALACION.md` (Python, FFmpeg, git y tu agente).
2. **Abre tu agente** en esta carpeta y dile "Hola, quiero hacer un video". La primera vez te hace las preguntas de tu perfil.
3. **Úsalo**: `GUIA.md` explica qué decirle, dónde van tus clips y dónde quedan los videos.

| Archivo | Para qué |
|---|---|
| `GUIA.md` | cómo se usa: comandos, estructura, entradas y salidas |
| `INSTALACION.md` | lo que hay que instalar antes |
| `FLUJO.md` | el flujo exacto que sigue el agente |
| `AGENTS.md` | instrucciones de arranque para cualquier agente |
| `perfil.schema.yaml` | esquema estándar del perfil (campos y preguntas) |
| `ejemplos/` | perfil y episodios llenos con datos de prueba |
| `ARQUITECTURA.md` | referencia técnica de las herramientas |
