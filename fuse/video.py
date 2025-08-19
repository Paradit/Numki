import subprocess
from pathlib import Path
from typing import List
from fuse.overlay import make_text_panel, build_bar_image
from fuse.utils import humanize_name, parse_tuple_ints, ensure_dir
import imageio_ffmpeg

def run_ffmpeg(cmd, logger):
    logger.debug("FFmpeg-Befehl: " + " ".join(cmd))
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if proc.returncode != 0:
        logger.error(proc.stdout)
        raise RuntimeError(f"FFmpeg fehlgeschlagen: Exit {proc.returncode}")
    else:
        # die letzten Zeilen reichen zur Orientierung
        tail = proc.stdout.splitlines()[-10:]
        for line in tail:
            logger.debug(line)

def _calc_bars_and_fonts(TH: int, TW: int, cfg):
    title_rel = float(cfg["Overlay"]["title_rel_size"])
    label_rel = float(cfg["Overlay"]["label_rel_size"])
    top_rel = float(cfg["Overlay"]["top_margin_rel"])
    bottom_rel = float(cfg["Overlay"]["bottom_margin_rel"])
    side_rel = float(cfg["Overlay"]["side_margin_rel"])

    title_bar_h = int(TH * (title_rel + top_rel))
    label_bar_h = int(TH * (label_rel + bottom_rel))
    side_margin_px = int(TW * side_rel)

    title_font_size = int(TH * title_rel)
    label_font_size = int(TH * label_rel)

    return title_bar_h, label_bar_h, side_margin_px, title_font_size, label_font_size

def _build_title_and_label_images(TW: int, TH: int, title: str, label_texts: List[str], cfg, work: Path, logger):
    bg_color = parse_tuple_ints(cfg["Overlay"]["bg_color"])
    text_color = parse_tuple_ints(cfg["Text"]["text_color"])
    stroke_color = parse_tuple_ints(cfg["Text"]["stroke_color"])
    stroke_width = int(cfg["Text"]["stroke_width"])
    align = cfg["Text"]["align"].strip().lower()
    line_height = float(cfg["Text"]["line_height"])
    uppercase = cfg["Text"].getboolean("uppercase")
    shadow = cfg["Text"].getboolean("shadow")
    shadow_offset = parse_tuple_ints(cfg["Text"]["shadow_offset"])
    shadow_blur = int(cfg["Text"]["shadow_blur"])
    shadow_opacity = float(cfg["Text"]["shadow_opacity"])
    safe_fonts = [f.strip() for f in cfg["Fonts"]["safe_fonts"].split(",")]

    title_bar_h, label_bar_h, side_margin_px, title_font_size, label_font_size = _calc_bars_and_fonts(TH, TW, cfg)

    # Titel
    title_img = make_text_panel(
        title, TW - 2*side_margin_px, title_bar_h,
        title_font_size, text_color, stroke_color, stroke_width, safe_fonts,
        align=align, line_height=line_height, uppercase=uppercase,
        shadow=shadow, shadow_offset=shadow_offset, shadow_blur=shadow_blur,
        shadow_opacity=shadow_opacity, side_margin_px=side_margin_px
    )
    title_bar_img = build_bar_image(TW, title_bar_h, title_img, bg=bg_color)
    title_png = work / "title.png"
    title_bar_img.save(title_png)
    logger.debug(f"Titel-Bar gespeichert: {title_png}")

    # Labels (pro Clip)
    label_pngs = []
    for i, label in enumerate(label_texts, start=1):
        label_img = make_text_panel(
            label, TW - 2*side_margin_px, label_bar_h,
            label_font_size, text_color, stroke_color, stroke_width, safe_fonts,
            align=align, line_height=line_height, uppercase=False,
            shadow=shadow, shadow_offset=shadow_offset, shadow_blur=shadow_blur,
            shadow_opacity=shadow_opacity, side_margin_px=side_margin_px
        )
        label_bar_img = build_bar_image(TW, label_bar_h, label_img, bg=bg_color)
        label_png = work / f"label_{i:03d}.png"
        label_bar_img.save(label_png)
        label_pngs.append(label_png)
    return title_png, label_pngs, title_bar_h, label_bar_h

def process_clips(folder: Path, title: str, cfg, logger):
    TW, TH = int(cfg["Video"]["target_width"]), int(cfg["Video"]["target_height"])
    fps = int(cfg["Video"]["fps"])
    audio_fps = int(cfg["Video"]["audio_fps"])
    crop_right = int(cfg["Crop"]["right"])
    crop_bottom = int(cfg["Crop"]["bottom"])
    count = int(cfg["General"]["count"])

    # Arbeitsordner
    work = folder / "__fuse_work"
    out_tmp = work / "tmp_parts"
    ensure_dir(work)
    ensure_dir(out_tmp)

    # Videos suchen
    video_exts = [e.strip().lower() for e in cfg["Video"]["video_exts"].split(",")]
    vids = [p for p in sorted(folder.iterdir()) if p.is_file() and p.suffix.lower() in video_exts]
    if not vids:
        logger.error("Keine Videos gefunden")
        return []
    vids = vids[:count]
    logger.info(f"{len(vids)} Videos ausgewählt")

    # Titel/Label PNGs vorbereiten
    label_texts = [f"{i}. {humanize_name(p)}" for i, p in enumerate(vids, start=1)]
    title_png, label_pngs, title_bar_h, label_bar_h = _build_title_and_label_images(
        TW, TH, title, label_texts, cfg, work, logger
    )

    bg_color = parse_tuple_ints(cfg["Overlay"]["bg_color"])
    bg_hex = "0x%02x%02x%02x" % bg_color

    part_files = []
    for i, src in enumerate(vids, start=1):
        label_png = label_pngs[i-1]
        out_file = out_tmp / f"part_{i:03d}.mp4"

        # Filter-Chain:
        # 1) vorab croppen (rechts/unten), 2) skalieren+letterbox, 3) Titel oben, 4) Label unten
        filter_chain = (
            f"[0:v]crop=iw-{crop_right}:ih-{crop_bottom}:0:0,"
            f"scale={TW}:{TH}:force_original_aspect_ratio=decrease,"
            f"pad={TW}:{TH}:(ow-iw)/2:(oh-ih)/2:{bg_hex}[base];"
            f"[base][1:v]overlay=0:0[top];"
            f"[top][2:v]overlay=0:main_h-overlay_h[outv]"
        )

        cmd = [
            cfg["General"]["ffmpeg_path"] or imageio_ffmpeg.get_ffmpeg_exe(),
            "-y",
            "-i", str(src),
            "-i", str(title_png),
            "-i", str(label_png),
            "-filter_complex", filter_chain,
            "-map", "[outv]",
            "-map", "0:a?",
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-r", str(fps),
            "-c:a", "aac",
            "-ar", str(audio_fps),
            str(out_file),
        ]

        logger.info(f"Verarbeite: {src.name}")
        run_ffmpeg(cmd, logger)
        part_files.append(out_file)

    return part_files

def concat_clips(parts: List[Path], cfg, logger):
    if not parts:
        logger.error("Keine Teilclips zum Zusammenfügen")
        return

    lst = parts[0].parent / "__concat_list.txt"
    with lst.open("w", encoding="utf-8") as f:
        for p in parts:
            f.write(f"file '{str(p)}'\n")

    out_file = Path(cfg["Video"]["output_path"]).resolve()
    ensure_dir(Path(out_file).parent)
    cmd = [
        cfg["General"]["ffmpeg_path"] or imageio_ffmpeg.get_ffmpeg_exe(),
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(lst),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        str(out_file),
    ]
    logger.info("Füge Teilclips zusammen …")
    run_ffmpeg(cmd, logger)
    logger.info(f"Ausgabe: {out_file}")
