import configparser
from pathlib import Path

def load_config(path: str):
    """
    INI-Datei laden und als ConfigParser zurückgeben.
    - behält Groß-/Kleinschreibung der Keys
    """
    cfg = configparser.ConfigParser()
    cfg.optionxform = str
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Config-Datei nicht gefunden: {p.resolve()}")
    cfg.read(p, encoding="utf-8")
    return cfg
