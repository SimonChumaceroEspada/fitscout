# FitScout demo videos

## v3 (current): HyperFrames + real screen recordings, continuous motion

| File | Language | Voice | Length |
|---|---|---|---|
| `docs/videos/fitscout-demo-v3-en.mp4` | English | en-US-AriaNeural (-5%) | 1:17 |
| `docs/videos/fitscout-demo-v3-es.mp4` | Spanish | es-MX-DaliaNeural (-5%) | 1:22 |

1280x720, H.264 + AAC, animated captions, top progress bar. The player page is
`docs/index.html` (GitHub Pages). Renders go to `fitscout-hf/renders/` (local);
copy the final files to `docs/videos/`.

Built with [HyperFrames](https://github.com/heygen-com/hyperframes) (Apache 2.0):
GSAP-animated intro, scoring and calibration scenes are composed in HTML, and the
middle scenes are real Playwright recordings of the live site (cursor visible,
real clicks, real progress, real report scroll, real job finder results).
Scripts word for word: `SCRIPT-V3-EN.txt` / `SCRIPT-V3-ES.txt`.

v3 changes vs v2: element reveals are spread over each scene's full duration
instead of finishing in the first seconds, still scenes get drifting background
blobs and bobbing cards/pills, clip scenes get a stronger Ken Burns camera move,
and narration pauses are tightened (`tighten_audio.py`, originals in
`fitscout-hf/assets/audio-*-orig/`, local only). Verified: no second is fully
static (frame-diff check at 2 fps), longest audio silence 0.97s.

### Regenerate v3

```powershell
# 1) Record the site (needs the project venv with playwright + edge-tts + imageio-ffmpeg)
.venv\Scripts\python demo-video\record_site.py            # all four clips

# 2) Build compositions (fits clip speeds to the narration; TTS is cached per scene)
.venv\Scripts\python demo-video\build_hf.py

# 3) If voices were re-recorded, tighten the long TTS pauses, then rebuild
.venv\Scripts\python demo-video\tighten_audio.py
.venv\Scripts\python demo-video\build_hf.py

# 4) Render (needs ffmpeg/ffprobe: unpack the Gyan essentials zip into demo-video/tools/)
$bin="demo-video\tools\ff\ffmpeg-9.1-essentials_build\bin"
$env:HYPERFRAMES_FFMPEG_PATH="$bin\ffmpeg.exe"; $env:HYPERFRAMES_FFPROBE_PATH="$bin\ffprobe.exe"; $env:PATH="$bin;$env:PATH"
cd demo-video\fitscout-hf
npx hyperframes render -c index-en.html -o renders/fitscout-v3-en.mp4 -f 30 --video-frame-format png --frames-cache-dir .hf-cache
npx hyperframes render -c index-es.html -o renders/fitscout-v3-es.mp4 -f 30 --video-frame-format png --frames-cache-dir .hf-cache
```

Notes: clip playback rates are fitted automatically in `build_hf.py` (delete
`assets/audio-en|es/*.mp3` to re-record voices after editing texts or changing
`VOICES`, then run `tighten_audio.py`). The demo site DNS is flaky from Chromium
sometimes; `record_site.py` pre-resolves it.

## Older versions

v1 (Pillow slideshow) and v2 (same HyperFrames build without continuous motion)
are replaced by v3. Their local files are not part of the repo.
