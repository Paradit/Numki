# Fuse (FFmpeg Edition)

Kurzvideo-Pipeline mit **FFmpeg + PIL**:
- Cropping rechts/unten (Standard: **10 px**) – per `[Crop]` konfigurierbar
- Letterboxing auf **1080×1920** (9:16) mit frei wählbarer Hintergrundfarbe
- **Titel oben** & **Label unten** als PNG-Balken (saubere Lesbarkeit)
- Typografie (Font, Stroke, Shadow, Align, Line-Height) über `[Text]`
- Saubere Konfig & Logging

## Installation

```powershell
# im venv
pip install -r fuse/requirements.txt
