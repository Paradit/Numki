import logging, sys
from datetime import datetime
from pathlib import Path
import re

def ensure_dir(path: Path | str) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p

def setup_logger(log_dir: Path):
    log_dir = ensure_dir(log_dir)
    ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_path = log_dir / f"{ts}.log"

    logger = logging.getLogger("fuse")
    logger.setLevel(logging.DEBUG)

    fh = logging.FileHandler(log_path, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))

    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))

    # doppelte Handler vermeiden
    if not logger.handlers:
        logger.addHandler(fh)
        logger.addHandler(ch)

    return logger, log_path

def humanize_name(path: Path) -> str:
    """Dateiname -> schöner Anzeigename (Unterstriche/Minus ersetzen)."""
    name = path.stem
    return re.sub(r"[_\\-]+", " ", name).strip()

def parse_tuple_ints(csv: str) -> tuple[int, ...]:
    return tuple(int(x.strip()) for x in csv.split(",") if x.strip())
