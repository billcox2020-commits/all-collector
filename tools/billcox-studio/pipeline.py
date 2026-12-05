"""Private archive intake and deterministic FFmpeg review exports."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
EXPORTS = ROOT / "exports"
VAULT = ROOT / "vault"

CATEGORY = {
    "자동차": r"gtr|gt-r|jdm|supercar|자동차",
    "스니커즈·패션": r"sneaker|fashion|스니커즈|빈티지",
    "복원·소재": r"restor|dye|fabric|복원|염색|소재",
    "의류·커스텀": r"apparel|custom|의류|커스텀",
    "AI·프로젝트": r"\bai\b|codex|프로젝트",
    "CHESS & FOX": r"chess|fox",
    "희귀 제품·아카이브": r"rare|archive|희귀|아카이브",
}
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".tiff"}
VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}


def run(*args):
    subprocess.run(args, check=True)


def archive(source, visibility):
    destination = VAULT / visibility
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    assets = []
    for file in sorted(source.rglob("*")):
        if file.is_symlink() or not file.is_file():
            continue
        suffix = file.suffix.lower()
        media = "image" if suffix in IMAGE_SUFFIXES else "video" if suffix in VIDEO_SUFFIXES else "record"
        with file.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        stored = destination / (digest + suffix)
        if not stored.exists():
            with tempfile.TemporaryDirectory(dir=destination) as temp:
                copy = Path(temp) / "asset"
                shutil.copyfile(file, copy)
                with copy.open("rb") as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                        raise ValueError(f"Source changed during intake: {file.name}")
                copy.replace(stored)
        label = str(file.relative_to(source))
        assets.append({"file": label, "sha256": digest, "media": media,
                       "categories": [key for key, pattern in CATEGORY.items()
                                      if re.search(pattern, label, re.I)] or ["미분류"]})
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=destination, delete=False) as temp:
        json.dump(assets, temp, ensure_ascii=False, indent=2)
    Path(temp.name).replace(destination / "index.json")
    return len(assets)


def font(size, bold=False):
    face = "Bold" if bold else "Regular"
    folder = Path("/usr/share/fonts/opentype/noto")
    return ImageFont.truetype(str(folder / f"NotoSansCJK-{face}.ttc"), size, index=1)


def frame(photo, shot, size, index, count):
    width, height = size
    unit = min(width, height) / 1080
    px = lambda n: round(n * unit)
    image = Image.new("RGB", size, "#101319")
    draw = ImageDraw.Draw(image)
    margin = px(65)
    amber = "#ffbd78"
    top = round(height * .17)
    photo_height = round(height * (.46 if height > width else .56))
    x, y, zoom = shot.get("crop", [.5, .5, 1])
    if not 0 <= x <= 1 or not 0 <= y <= 1 or not 1 <= zoom <= 4:
        raise ValueError("Invalid crop")
    box_w, box_h = photo.width / zoom, photo.height / zoom
    left = min(max(0, x * photo.width - box_w / 2), photo.width - box_w)
    upper = min(max(0, y * photo.height - box_h / 2), photo.height - box_h)
    cropped = photo.crop((left, upper, left + box_w, upper + box_h))
    photo = ImageOps.fit(cropped, (width - 2 * margin, photo_height), method=Image.Resampling.LANCZOS)
    image.paste(photo, (margin, top))
    draw.text((margin, px(48)), "BILLCOX / FIELD ARCHIVE", font=font(px(32), True), fill=amber)
    draw.text((width-margin, px(51)), f"{index+1:02d} / {count:02d}", anchor="ra", font=font(px(24)), fill="#c0c8d3")
    stage = "OPENING" if index == 0 else "CLOSING" if index == count - 1 else "DETAIL"
    baseline = top + photo_height
    draw.text((margin, baseline+px(24)), stage, font=font(px(25), True), fill=amber)
    for key, offset, base, color in (("ko", 64, 54, "#f3f0ea"), ("en", 133, 34, "#c4cbd3")):
        label = shot[key]
        size_px = px(base)
        while size_px > 1 and draw.textlength(label, font=font(size_px, key == "ko")) > width - 2*margin:
            size_px -= 1
        draw.text((margin, baseline+px(offset)), label, font=font(size_px, key == "ko"), fill=color)
    draw.rectangle((margin, height-px(64), width-margin, height-px(60)), fill="#373b42")
    draw.rectangle((margin, height-px(64), margin+round((width-2*margin)*(index+1)/count), height-px(60)), fill=amber)
    return image


def srt_time(ms):
    seconds, millis = divmod(ms, 1000)
    minutes, secs = divmod(seconds, 60)
    hours, mins = divmod(minutes, 60)
    return f"{hours:02}:{mins:02}:{secs:02},{millis:03}"


def story_source(folder, name):
    path = (folder / name).resolve()
    private = (VAULT / "private").resolve()
    if not path.is_relative_to(folder) or path.is_relative_to(private):
        raise ValueError("Media must be inside the review source folder")
    return path


def render(manifest):
    manifest = manifest.resolve()
    if manifest.is_relative_to((VAULT / "private").resolve()):
        raise ValueError("Private manifests cannot produce review exports")
    story = json.loads(manifest.read_text())
    if story.get("access") != "review" or not re.fullmatch(r"[a-z0-9-]{1,60}", story["id"]):
        raise ValueError("Review manifest and valid id required")
    shots = story["shots"]
    if not 2 <= len(shots) <= 30:
        raise ValueError("Use 2–30 shots")
    EXPORTS.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".render-", dir=EXPORTS) as temp:
        work = Path(temp)
        for shot in shots:
            if not 1 <= shot["seconds"] <= 60:
                raise ValueError("Shot duration must be 1–60 seconds")
            for language in ("ko", "en"):
                if not 1 <= len(shot[language]) <= 120 or "\n" in shot[language] or "\r" in shot[language]:
                    raise ValueError("Use one subtitle line of up to 120 characters")
        for key, size in (("vertical", (1080, 1920)), ("landscape", (1920, 1080)), ("carousel", (1080, 1350))):
            concat = []
            for i, shot in enumerate(shots):
                source = story_source(manifest.parent, shot["file"])
                if source.suffix.lower() in VIDEO_SUFFIXES:
                    still = work / "video-still.png"
                    still.unlink(missing_ok=True)
                    run("ffmpeg", "-v", "error", "-y", "-ss", str(shot.get("at", 0)), "-i", str(source),
                        "-frames:v", "1", str(still))
                    source = still
                with Image.open(source) as raw:
                    canvas = frame(ImageOps.exif_transpose(raw).convert("RGB"), shot, size, i, len(shots))
                if key == "carousel":
                    canvas.save(work / f"carousel-{i+1:02d}.jpg", quality=93)
                else:
                    name = f"{key}-{i:02d}"
                    canvas.save(work / (name + ".png"))
                    if key == "landscape" and i == 0:
                        canvas.save(work / "thumbnail.jpg", quality=94)
                    run("ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "24",
                        "-i", str(work / (name + ".png")), "-t", str(shot["seconds"]),
                        "-c:v", "libx264", "-threads", "3", "-preset", "veryfast", "-crf", "20",
                        "-pix_fmt", "yuv420p", str(work / (name + ".mp4")))
                    concat.append(f"file '{name}.mp4'")
            if concat:
                listing = work / "concat.txt"
                listing.write_text("\n".join(concat) + "\n")
                run("ffmpeg", "-v", "error", "-f", "concat", "-safe", "1", "-i", str(listing),
                    "-c", "copy", "-movflags", "+faststart", str(work / (key + ".mp4")))
        for language in ("ko", "en"):
            start = 0
            lines = []
            for i, shot in enumerate(shots, 1):
                end = start + round(shot["seconds"] * 1000)
                lines.append(f"{i}\n{srt_time(start)} --> {srt_time(end)}\n{shot[language]}\n")
                start = end
            (work / f"{language}.srt").write_text("\n".join(lines), encoding="utf-8")
        formats = {
            "YouTube Shorts": ("vertical.mp4", shots[0]["ko"], shots[0]["en"], "짧은 영상으로 만나는 아카이브", "#Shorts"),
            "Instagram Reels": ("vertical.mp4", story["name"], story["name_en"], "장면별 디테일을 살펴보세요.", "#BILLCOX"),
            "YouTube 롱폼": ("landscape.mp4", story["name"] + " — 아카이브", story["name_en"] + " — Archive", "가로형 편집본", ""),
            "Instagram 게시물": ("carousel-01.jpg", story["name"], story["name_en"], "컬렉션에서 꺼낸 한 장.", "#BILLCOX"),
            "Instagram 캐러셀": ("carousel-01.jpg", story["name"] + " — 이미지 기록", story["name_en"] + " — Photo notes", "슬라이드를 넘겨 디테일을 확인하세요.", "#BILLCOX"),
        }
        details = " · ".join([story["category"], story["period"], story["material"]])
        drafts = {}
        for platform, (file, title, title_en, lead, tags) in formats.items():
            description = "\n".join(filter(None, (lead, details, tags)))
            drafts[platform] = {"asset": file, "title": title + " | BILLCOX",
                                "title_en": title_en + " | BILLCOX", "description": description,
                                "link": story.get("links", {}).get(platform, story.get("link", ""))}
        (work / "drafts.json").write_text(json.dumps(drafts, ensure_ascii=False, indent=2))
        allowed = [*work.glob("carousel-*.jpg"), *(work / file for file in
                   ("vertical.mp4", "landscape.mp4", "ko.srt", "en.srt", "thumbnail.jpg", "drafts.json"))]
        version = hashlib.sha256()
        for file in sorted(allowed):
            version.update(file.name.encode())
            with file.open("rb") as stream:
                version.update(hashlib.file_digest(stream, "sha256").digest())
        target = EXPORTS / f"{story['id']}-{version.hexdigest()[:16]}"
        if not target.exists():
            staging = work / "delivery"
            staging.mkdir()
            for file in allowed:
                file.replace(staging / file.name)
            try:
                staging.rename(target)
            except OSError:
                if not target.is_dir():
                    raise
        return target


def convert(source, target, ratio):
    source, target = source.resolve(), target.resolve()
    if target.exists() or target.suffix.lower() != ".mp4":
        raise ValueError("Specify a new MP4 output path")
    if source.is_relative_to((VAULT / "private").resolve()) and not target.is_relative_to((VAULT / "private").resolve()):
        raise ValueError("Derivatives of private originals must stay in the private vault")
    width, height = {"9:16": (1080, 1920), "16:9": (1920, 1080), "4:5": (1080, 1350)}[ratio]
    filters = ("scale=trunc(iw*sar/2)*2:ih,setsar=1,"
               f"scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
               f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2")
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        output = Path(temp) / "converted.mp4"
        run("ffmpeg", "-v", "error", "-i", str(source), "-map", "0:v:0", "-map", "0:a:0?",
            "-map_metadata", "-1", "-vf", filters, "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-threads", "3", "-c:a", "aac", "-movflags", "+faststart", str(output))
        target.hardlink_to(output)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    ingest = commands.add_parser("archive")
    ingest.add_argument("folder", type=Path)
    ingest.add_argument("--visibility", choices=["private", "review"], default="private")
    export = commands.add_parser("render")
    export.add_argument("manifest", type=Path)
    resize = commands.add_parser("convert")
    resize.add_argument("source", type=Path)
    resize.add_argument("target", type=Path)
    resize.add_argument("--ratio", choices=["9:16", "16:9", "4:5"], required=True)
    args = parser.parse_args()
    if args.command == "archive":
        if not args.folder.is_dir() or VAULT.is_relative_to(args.folder.resolve()) or args.folder.resolve().is_relative_to(VAULT):
            parser.error("Use a separate source directory")
        print(f"Indexed {archive(args.folder.resolve(), args.visibility)} assets")
    elif args.command == "render":
        print(render(args.manifest))
    else:
        print(convert(args.source, args.target, args.ratio))
