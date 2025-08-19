from fuse.config import load_config
from fuse.utils import setup_logger
from fuse.video import process_clips, concat_clips
import argparse
from pathlib import Path
import time

def main():
    parser = argparse.ArgumentParser(description="Fuse (FFmpeg) – Hochkant-Shorts mit Titel/Label.")
    # WICHTIG: default = fuse/config.ini (nicht das Arbeitsverzeichnis)
    parser.add_argument(
        "--config",
        default=str(Path(__file__).with_name("config.ini")),
        help="Pfad zur config.ini (Default: fuse/config.ini)"
    )
    parser.add_argument("folder", help="Ordner mit Quellvideos")
    parser.add_argument("title", help="Titeltext für die obere Leiste")
    args = parser.parse_args()

    start = time.time()
    cfg = load_config(args.config)

    # Robust gegen fehlende [General]-Section
    try:
        log_dir = Path(cfg["General"]["log_dir"])
    except KeyError:
        # Fallback: ./log relativ zum aktuellen Arbeitsverzeichnis
        log_dir = Path("./log")
        print("Warnung: Section [General] oder Key 'log_dir' fehlt in config.ini – verwende ./log")

    logger, log_path = setup_logger(log_dir)
    logger.info(f"Nutze Konfiguration: {Path(args.config).resolve()}")

    parts = process_clips(folder=Path(args.folder), title=args.title, cfg=cfg, logger=logger)
    concat_clips(parts, cfg=cfg, logger=logger)

    elapsed = time.time() - start
    print(f"✅ Fertig. Log: {log_path}, Dauer: {elapsed:.2f} s")

if __name__ == "__main__":
    main()
