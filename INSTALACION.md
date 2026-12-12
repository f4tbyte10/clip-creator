# Instalación (se hace una vez, antes de empezar)

Necesitas 4 cosas: **Python 3.9 o superior**, **FFmpeg**, **git** y **un agente de IA** que trabaje en la terminal (Claude Code, Codex u otro). Con eso, el agente hace el resto.

## 1. Programas del sistema

**macOS** (con [Homebrew](https://brew.sh)):
```bash
brew install python ffmpeg git
```

**Windows** (PowerShell):
```powershell
winget install Python.Python.3.12 Gyan.FFmpeg Git.Git
```
Cierra y vuelve a abrir la terminal para que tome los programas nuevos.

**Linux** (Debian/Ubuntu):
```bash
sudo apt install python3 python3-venv ffmpeg git fonts-dejavu
```

## 2. El agente
Instala tu agente siguiendo su documentación oficial y comprueba que abre en la terminal.

## 3. El proyecto
```bash
git clone <url-del-repo> procesador-clips
cd procesador-clips
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt          # Windows: .venv\Scripts\pip install -r requirements.txt
```

## 4. Comprobar que todo funciona
```bash
ffmpeg -version
ffprobe -version
.venv/bin/python -c "import cv2, numpy, PIL, yaml; print('ok')"   # Windows: .venv\Scripts\python ...
```
Las tres órdenes deben responder sin errores. Si no sabes resolver un error, abre el agente y pégale el mensaje: la fase 0 de `FLUJO.md` lo guía.

## 5. Fuentes de los textos (solo si hace falta)
Los textos del video usan Impact y Arial del sistema (macOS y Windows) o DejaVu (Linux). Para usar otra fuente, o si sale el error "No encontré una fuente", copia dos archivos `.ttf` así:
```
fuentes/titulo.ttf   ← textos grandes del video
fuentes/texto.ttf    ← textos chicos (hojas de revisión)
```

## Listo
Abre el agente en la carpeta del proyecto y sigue `GUIA.md`.
