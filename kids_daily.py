"""
Daily kids' Short: builds a 30-40s vertical video (counting / colors / shapes /
alphabet) and uploads it to YouTube as "made for kids".

Usage:
    python kids_daily.py make      # build next video only (check it first!)
    python kids_daily.py upload    # build next video and upload it
Requires: ffmpeg + ffprobe on PATH, pip install -r requirements.txt
Optional: drop royalty-free .mp3 files into ./music for background music.
"""
import asyncio, json, math, subprocess, sys, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import edge_tts

ROOT = Path(__file__).parent
OUT = ROOT / "out"
STATE = ROOT / "state.json"
W, H = 1080, 1920
VOICE = "en-US-AnaNeural"  # child-like voice in edge-tts

PALETTE = {
    "red": (230, 60, 60), "blue": (60, 120, 230), "yellow": (250, 210, 50),
    "green": (70, 190, 90), "orange": (250, 140, 40), "purple": (150, 90, 210),
    "pink": (250, 130, 180), "brown": (150, 100, 60),
}
BGS = [(255, 244, 214), (214, 240, 255), (225, 255, 225), (255, 225, 240)]


# ---------- topics (add your own here) ----------
def counting(shape, plural):
    cols = list(PALETTE.values())
    scenes = [dict(say=f"Let's count {plural} from one to ten!", big="1 2 3", shape=None)]
    for n in range(1, 11):
        scenes.append(dict(say=f"{n}! {n} {plural if n > 1 else shape}.",
                           big=str(n), shape=(shape, n, cols[n % len(cols)])))
    scenes.append(dict(say="Great job! See you tomorrow!", big="Yay!", shape=("star", 3, PALETTE["yellow"])))
    return f"Count to 10 with {plural.title()}!", scenes


def colors_topic():
    scenes = [dict(say="Let's learn our colors!", big="Colors", shape=None)]
    for name, rgb in PALETTE.items():
        scenes.append(dict(say=f"{name.title()}! Can you say {name}?", big=name.title(),
                           shape=("circle", 1, rgb), bg=rgb, text_light=True))
    scenes.append(dict(say="Great job! See you tomorrow!", big="Yay!", shape=("star", 3, PALETTE["yellow"])))
    return "Learn Colors for Kids!", scenes


def shapes_topic():
    names = ["circle", "square", "triangle", "star", "heart", "rectangle"]
    cols = list(PALETTE.values())
    scenes = [dict(say="Let's learn our shapes!", big="Shapes", shape=None)]
    for i, s in enumerate(names):
        scenes.append(dict(say=f"This is a {s}! Can you say {s}?", big=s.title(),
                           shape=(s, 1, cols[i % len(cols)])))
    scenes.append(dict(say="Great job! See you tomorrow!", big="Yay!", shape=("star", 3, PALETTE["yellow"])))
    return "Learn Shapes for Kids!", scenes


def alphabet_topic():
    words = ["Apple", "Ball", "Cat", "Dog", "Egg", "Fish", "Goat", "Hat"]
    scenes = [dict(say="Let's learn our A B Cs!", big="ABC", shape=None)]
    for w in words:
        scenes.append(dict(say=f"{w[0]}! {w[0]} is for {w.lower()}.", big=f"{w[0]}{w[0].lower()}",
                           caption=w, shape=None))
    scenes.append(dict(say="Great job! See you tomorrow!", big="Yay!", shape=("star", 3, PALETTE["yellow"])))
    return "ABC Alphabet for Kids!", scenes


TOPICS = [
    lambda: counting("balloon", "balloons"),
    colors_topic,
    lambda: counting("star", "stars"),
    shapes_topic,
    lambda: counting("heart", "hearts"),
    alphabet_topic,
    lambda: counting("block", "blocks"),
]


# ---------- drawing ----------
def font(size):
    for p in ["C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/System/Library/Fonts/Supplemental/Arial Bold.ttf"]:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_shape(d, kind, cx, cy, r, fill):
    k = {"balloon": "circle", "block": "square"}.get(kind, kind)
    if k == "circle":
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)
    elif k == "square":
        d.rectangle([cx - r, cy - r, cx + r, cy + r], fill=fill)
    elif k == "rectangle":
        d.rectangle([cx - r * 1.4, cy - r * 0.8, cx + r * 1.4, cy + r * 0.8], fill=fill)
    elif k == "triangle":
        d.polygon([(cx, cy - r), (cx - r, cy + r), (cx + r, cy + r)], fill=fill)
    elif k == "star":
        pts = []
        for i in range(10):
            a = math.pi / 5 * i - math.pi / 2
            rr = r if i % 2 == 0 else r * 0.45
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        d.polygon(pts, fill=fill)
    elif k == "heart":
        d.ellipse([cx - r, cy - r, cx, cy], fill=fill)
        d.ellipse([cx, cy - r, cx + r, cy], fill=fill)
        d.polygon([(cx - r, cy - r * 0.35), (cx + r, cy - r * 0.35), (cx, cy + r)], fill=fill)


def make_frame(scene, idx, path):
    bg = scene.get("bg", BGS[idx % len(BGS)])
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    light = scene.get("text_light")
    txt = (255, 255, 255) if light else (60, 50, 90)
    big = scene["big"]
    f = font(300 if len(big) <= 3 else 190)
    d.text((W / 2, 330), big, font=f, fill=txt, anchor="mm")
    if scene.get("caption"):
        d.text((W / 2, 1100), scene["caption"], font=font(170), fill=txt, anchor="mm")
    sh = scene.get("shape")
    if sh:
        kind, n, col = sh
        cols = 1 if n == 1 else (2 if n <= 4 else 3)
        rows = math.ceil(n / cols)
        r = 330 if n == 1 else (150 if n <= 4 else 115)
        gx, gy = r * 2.5, r * 2.4
        x0 = W / 2 - (cols - 1) * gx / 2
        y0 = 1180 - (rows - 1) * gy / 2
        for i in range(n):
            draw_shape(d, kind, x0 + (i % cols) * gx, y0 + (i // cols) * gy, r, col)
    img.save(path)


# ---------- audio / video ----------
def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


async def tts(text, path):
    await edge_tts.Communicate(text, VOICE, rate="-5%", pitch="+8Hz").save(str(path))


def build(day):
    title, scenes = TOPICS[day % len(TOPICS)]()
    work = OUT / f"day{day:04d}"
    work.mkdir(parents=True, exist_ok=True)
    clips = []
    for i, sc in enumerate(scenes):
        png, mp3, clip = work / f"s{i}.png", work / f"s{i}.mp3", work / f"s{i}.mp4"
        make_frame(sc, i, png)
        asyncio.run(tts(sc["say"], mp3))
        dur = max(duration(mp3) + 0.5, 2.4)
        run(["ffmpeg", "-y", "-loop", "1", "-i", str(png), "-i", str(mp3), "-af", "apad",
             "-t", f"{dur:.2f}", "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-ar", "44100", "-ac", "2", str(clip)])
        clips.append(clip)
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{c.name}'\n" for c in clips))
    joined = work / "joined.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)])
    final = work / "final.mp4"
    music = sorted((ROOT / "music").glob("*.mp3")) if (ROOT / "music").exists() else []
    if music:
        run(["ffmpeg", "-y", "-i", str(joined), "-stream_loop", "-1", "-i", str(random.choice(music)),
             "-filter_complex", "[1:a]volume=0.10[m];[0:a][m]amix=inputs=2:duration=first[a]",
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-shortest", str(final)])
    else:
        joined.replace(final)
    total = duration(final)
    print(f"Built {final} ({total:.1f}s) - {title}")
    if not 25 <= total <= 45:
        print("WARNING: length is outside the 30-40s target; adjust scene count or minimum scene time.")
    return title, final


# ---------- upload ----------
def upload(title, video):
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build as gbuild
    from googleapiclient.http import MediaFileUpload

    import os
    scopes = ["https://www.googleapis.com/auth/youtube.upload"]
    creds = Credentials(
        None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        scopes=scopes,
    )
    creds.refresh(Request())
    yt = gbuild("youtube", "v3", credentials=creds)
    body = {
        "snippet": {"title": f"{title} #shorts", "categoryId": "27",
                    "description": "Fun learning for toddlers and preschoolers! New video every day.\n#shorts #kids #learning",
                    "tags": ["kids", "toddler", "learning", "shorts"]},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": True,
                   "containsSyntheticMedia": True},
    }
    r = yt.videos().insert(part="snippet,status", body=body,
                           media_body=MediaFileUpload(str(video), resumable=True)).execute()
    print("Uploaded: https://youtube.com/watch?v=" + r["id"])


if __name__ == "__main__":
    import datetime
    mode = sys.argv[1] if len(sys.argv) > 1 else "make"
    day = datetime.date.today().toordinal()  # a new topic every day, no saved state needed
    title, video = build(day)
    if mode == "upload":
        upload(title, video)
