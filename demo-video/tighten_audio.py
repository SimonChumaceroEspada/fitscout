import re, subprocess, shutil
from pathlib import Path

import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()
BASE = Path(__file__).resolve().parent / "fitscout-hf" / "assets"
KEEP = 0.22      # seconds of silence kept on each side of a cut
MAXGAP = 0.45    # silences longer than this get trimmed

def dur_of(p):
    r = subprocess.run([FF, "-i", str(p)], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return int(m.group(1))*3600 + int(m.group(2))*60 + float(m.group(3))

def silences(p):
    r = subprocess.run([FF, "-i", str(p), "-af", "silencedetect=noise=-40dB:d=0.25", "-f", "null", "NUL"], capture_output=True, text=True)
    pairs = re.findall(r"silence_start: ([\d.]+).*?silence_end: ([\d.]+)", r.stderr, re.S)
    return [(float(a), float(b)) for a, b in pairs]

def tighten(p):
    total = dur_of(p)
    ranges, pos = [], 0.0
    for s, e in silences(p):
        if e - s > MAXGAP and s > pos:
            ranges.append((pos, min(s + KEEP, total)))
            pos = max(s + KEEP, e - KEEP)
    ranges.append((pos, total))
    ranges = [(a, b) for a, b in ranges if b - a > 0.05]
    if len(ranges) < 2:
        print(p.name, "no cuts"); return
    filters, labels = [], []
    for i, (a, b) in enumerate(ranges):
        filters.append(f"[0:a]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS[a{i}]")
        labels.append(f"[a{i}]")
    fc = ";".join(filters) + ";" + "".join(labels) + f"concat=n={len(ranges)}:v=0:a=1[out]"
    tmp = p.with_suffix(".tmp.mp3")
    subprocess.run([FF, "-y", "-i", str(p), "-filter_complex", fc, "-map", "[out]", "-c:a", "libmp3lame", "-q:a", "3", str(tmp)], capture_output=True, check=True)
    shutil.move(str(tmp), str(p))
    print(p.parent.name, p.name, f"{total:.1f}s -> {dur_of(p):.1f}s ({len(ranges)} segs)")

for lang in ("en", "es"):
    adir = BASE / f"audio-{lang}"
    bak = BASE / f"audio-{lang}-orig"
    bak.mkdir(exist_ok=True)
    for p in sorted(adir.glob("s*.mp3")):
        if not (bak / p.name).exists():
            shutil.copy(p, bak / p.name)
        tighten(p)
print("done")
