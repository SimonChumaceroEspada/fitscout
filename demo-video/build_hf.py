#!/usr/bin/env python3
"""Build HyperFrames compositions (EN/ES) for the FitScout v3 demo.

Real Playwright screen recordings (assets/raw/*.mp4 from record_site.py)
are remixed with GSAP-animated explainer scenes. Voices: edge-tts neural
(en en-US-AriaNeural, es es-MX-DaliaNeural, -5%; candidates in
voice-samples/). Each clip's playback rate is fitted to its narration
length. v3: reveals are spread over each scene's full duration, still
scenes get drifting background blobs and bobbing elements, clip scenes
get a stronger Ken Burns camera, and a top progress bar runs throughout
so no second is fully static.

Usage: .venv\\Scripts\\python demo-video\\build_hf.py
Then render from fitscout-hf/:
  npx hyperframes render -c index-en.html -o renders/fitscout-demo-en.mp4 ...
"""
import asyncio
import re
import subprocess
from pathlib import Path

import edge_tts
import imageio_ffmpeg

HERE = Path(__file__).resolve().parent
PROJ = HERE / "fitscout-hf"
ASSETS = PROJ / "assets"
RAW = ASSETS / "raw"
CLIPS = ASSETS / "clips"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

VOICES = {"en": ("en-US-AriaNeural", "-5%"), "es": ("es-MX-DaliaNeural", "-5%")}

# kind: title | clip | scoring | calibration | close
SCENES = [
    dict(kind="title",
         caption={"en": "Blind applying hides the proof.", "es": "Postularse a ciegas oculta la prueba."},
         narration={"en": "Applying blind is the problem. A score like 82 percent does not show what your CV proves. FitScout checks the proof, line by line.",
                    "es": "Postularse a ciegas es el problema. Un puntaje genérico no muestra qué prueba tu CV. FitScout verifica la prueba, línea por línea."}),
    dict(kind="clip", file="home.mp4", mstart=1.0, mend=None,
         caption={"en": "Paste the JD · Add your CV · Analyze fit", "es": "Pega el aviso · Agrega tu CV · Analyze fit"},
         narration={"en": "Paste a job description, add your CV as PDF or text, and press Analyze fit. Company and role are optional.",
                    "es": "Pegas el aviso, agregas tu CV en PDF o como texto, y presionas Analyze fit. Empresa y rol son opcionales."}),
    dict(kind="clip", file="sample.mp4", mstart=2.2, mend=None,
         caption={"en": "One click fills the sample", "es": "Un clic llena el ejemplo"},
         narration={"en": "Or try the sample. One click fills a real CV and a real job post.",
                    "es": "O prueba el ejemplo. Un clic llena un CV real y un aviso real."}),
    dict(kind="clip", file="analyze.mp4", mstart=4.8, mend=9.0,
         caption={"en": "Real steps, not a timer", "es": "Pasos reales, no un temporizador"},
         narration={"en": "Real steps run live: upload, parse, match, report, done.",
                    "es": "Pasos reales, en vivo: subir, analizar, comparar, reporte, listo."}),
    dict(kind="clip", file="analyze.mp4", mstart=8.4, mend=None,
         caption={"en": "Evidence for every requirement", "es": "Evidencia de cada requisito"},
         narration={"en": "Most requirements covered, one clear gap. Every requirement shows its exact evidence lines. Partial proof counts as needs review, never covered.",
                    "es": "Casi todo cubierto, un faltante claro. Cada requisito muestra sus líneas de evidencia exactas. Lo parcial queda en revisión, nunca como cubierto."}),
    dict(kind="clip", file="jobs.mp4", mstart=5.0, mend=None,
         caption={"en": "Jobs for you, from free APIs", "es": "Empleos para ti, desde APIs gratuitas"},
         narration={"en": "No job in sight? Jobs for you searches free APIs from your CV and deduplicates the results. Paste the full post for a real score.",
                    "es": "¿Sin empleo en vista? Empleos para ti busca en APIs gratuitas desde tu CV y elimina duplicados. Pega el aviso completo para un puntaje real."}),
    dict(kind="scoring",
         caption={"en": "Exact scoring: 5-line window", "es": "Puntaje exacto: ventana de 5 líneas"},
         narration={"en": "Embeddings only find candidate lines. The verdict is exact: whole-word checks in a five-line window. Words must appear together, or they do not count.",
                    "es": "Los embeddings solo buscan líneas candidatas. El veredicto es exacto: palabra completa en una ventana de cinco líneas. Las palabras deben estar juntas, o no cuentan."}),
    dict(kind="calibration",
         caption={"en": "20 golden pairs. All pass.", "es": "20 pares dorados. Todos pasan."},
         narration={"en": "Calibrated, not guessed. Twenty golden pairs: eight fit at ten, three stretch at four, nine no-fit at zero. All pass.",
                    "es": "Calibrado, no adivinado. Veinte pares dorados: ocho compatibles en diez, tres intermedios en cuatro, nueve no compatibles en cero. Todos pasan."}),
    dict(kind="close", caption=None,
         narration={"en": "FitScout. Proof, not vibes. Live at fitscout-simon dot duckdns dot org.",
                    "es": "FitScout. Prueba, no vibraciones. En vivo en fitscout-simon punto duckdns punto org."}),
]

L10N = {
    "en": dict(tagline_words=["Proof,", "not", "vibes."], sub="What your CV can prove, line by line.",
               fit="STRONG FIT", scoring_h="Exact scoring",
               boxes=[("CV lines", "Split by line"), ("5-line window", "Whole-word checks"), ("All groups together?", "In the same window")],
               outs=[("COVERED", "Counts toward score", "blue"), ("PARTIAL", "Needs review · 0 points", "amber"), ("GAP", "Missing terms listed", "grey")],
               scoring_note="Embeddings retrieve candidate lines only. The exact check is the verdict.",
               calib_h="Calibrated, not guessed",
               cards=[("8", "FIT", "10/10 each", "blue", 1.0), ("3", "STRETCH", "4/10 each", "amber", 0.4), ("9", "NO-FIT", "0/10 each", "grey", 0.04)],
               calib_foot="20 golden pairs. All pass. Real PDF pairs scored 8, 9, 8, 4, 0.",
               close_sub="Try the live demo", thanks="Thank you"),
    "es": dict(tagline_words=["Prueba,", "no", "vibraciones."], sub="Qué puede probar tu CV, línea por línea.",
               fit="COMPATIBILIDAD FUERTE", scoring_h="Puntaje exacto",
               boxes=[("Líneas del CV", "Dividido por línea"), ("Ventana de 5 líneas", "Palabra completa"), ("¿Todo junto?", "En la misma ventana")],
               outs=[("CUBIERTO", "Cuenta en el puntaje", "blue"), ("PARCIAL", "Necesita revisión · 0 puntos", "amber"), ("FALTANTE", "Términos faltantes", "grey")],
               scoring_note="Los embeddings (búsqueda por significado) solo recuperan candidatas. El chequeo exacto decide.",
               calib_h="Calibrado, no adivinado",
               cards=[("8", "COMPATIBLE", "10/10 cada uno", "blue", 1.0), ("3", "INTERMEDIO", "4/10 cada uno", "amber", 0.4), ("9", "NO COMPATIBLE", "0/10 cada uno", "grey", 0.04)],
               calib_foot="20 pares dorados, todos aprobados. Casos reales en PDF: 8, 9, 8, 4, 0.",
               close_sub="Prueba la demo en vivo", thanks="Gracias"),
}

CSS = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1280px;height:720px;overflow:hidden;background:#F7F5F1;font-family:Arial,Helvetica,sans-serif}
#root{position:relative;width:1280px;height:720px;background:#F7F5F1}
.clip{position:absolute}
.scene{inset:0}
.kick{color:#1d42dc;font-size:21px;font-weight:700;letter-spacing:.22em}
.big{font-size:76px;font-weight:700;color:#11141b;letter-spacing:-.01em;margin-top:14px}
.big .w{display:inline-block}
.sub{font-size:27px;color:#6a707c;margin-top:18px}
.bar{width:340px;height:10px;background:#e3ded2;border-radius:99px;margin-top:30px;overflow:hidden}
.barfill{height:100%;width:100%;background:#1d42dc;transform-origin:left center;border-radius:99px}
.scorecard{background:#fff;border:2px solid #ded8cd;border-radius:20px;padding:26px 34px;text-align:center;width:300px}
.scorecard .num{display:inline-block;font-size:92px;font-weight:700;color:#1d42dc;line-height:1}
.scorecard .den{display:inline-block;font-size:34px;font-weight:700;color:#8a8f9a}
.scorecard .fit{font-size:18px;font-weight:700;letter-spacing:.14em;color:#1d42dc;margin-top:8px}
.cap{left:0;right:0;bottom:24px;width:max-content;max-width:1060px;margin:0 auto;background:rgba(13,18,32,.9);color:#fff;font-size:25px;font-weight:600;padding:13px 28px;border-radius:999px;text-align:center;z-index:50}
.vidwrap{inset:0;overflow:hidden;background:#000}
.vidwrap video{width:100%;height:100%;object-fit:cover;display:block}
.h2{font-size:42px;font-weight:700;color:#11141b}
.boxrow{display:flex;gap:18px;margin-top:52px}
.box{background:#fff;border:2px solid #ded8cd;border-radius:16px;padding:30px 18px;width:330px;text-align:center}
.box .bt{font-size:27px;font-weight:700;color:#11141b}
.box .bs{font-size:20px;color:#6a707c;margin-top:8px}
.arrow{align-self:center;font-size:30px;color:#8a8f9a;font-weight:700}
.pillrow{display:flex;gap:18px;margin-top:36px}
.pill{border-radius:16px;padding:24px;width:340px;text-align:center}
.pill .pt{font-size:26px;font-weight:700}
.pill .ps{font-size:19px;margin-top:6px}
.pill.blue{background:#1d42dc;color:#fff}
.pill.amber{background:#d9a020;color:#11141b}
.pill.grey{background:#e4e0d7;color:#11141b}
.note{font-size:22px;color:#6a707c;margin-top:34px;text-align:center}
.cardrow{display:flex;gap:28px;margin-top:40px}
.card{background:#fff;border:2px solid #ded8cd;border-radius:18px;width:380px;padding:28px;text-align:center;overflow:hidden}
.card .accent{height:10px;border-radius:99px;margin:-6px -6px 18px}
.card .num{font-size:84px;font-weight:700;line-height:1}
.card .lab{font-size:24px;font-weight:700;color:#11141b;margin-top:10px}
.card .sc{font-size:21px;color:#6a707c;margin-top:6px}
.card .track{height:9px;background:#e7e2d6;border-radius:99px;margin-top:18px;overflow:hidden}
.card .fill{height:100%;width:100%;transform-origin:left center;border-radius:99px}
.blue{background:#1d42dc}.amber{background:#d9a020}.grey{background:#9a9daa}
.foot{font-size:23px;color:#6a707c;margin-top:36px;text-align:center}
.closebg{background:#0d1530}
.urlpill{display:inline-block;background:#1d42dc;color:#fff;font-size:31px;font-weight:700;padding:18px 34px;border-radius:14px;margin-top:30px}
.stack{font-size:21px;color:#96a3c4;margin-top:26px}
.blob{position:absolute;border-radius:50%;background:rgba(29,66,220,.17)}
.blob2{position:absolute;border-radius:50%;background:rgba(217,160,32,.20)}
#prog{position:absolute;left:0;top:0;width:1280px;height:6px;z-index:60;background:rgba(13,18,32,.08)}
#progfill{height:100%;width:100%;background:#1d42dc;transform-origin:left center}
"""



def duration(path):
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


async def tts(text, voice, rate, out):
    await edge_tts.Communicate(text, voice, rate=rate).save(str(out))


def pad_clip(src, needed, out):
    span = duration(src)
    extra = needed - span + 0.05
    subprocess.run([FFMPEG, "-y", "-i", str(src), "-vf", f"tpad=stop_mode=clone:stop_duration={extra:.2f}",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", str(out)],
                   capture_output=True, check=True)


def build(lang):
    voice, rate = VOICES[lang]
    L = L10N[lang]
    adir = ASSETS / f"audio-{lang}"
    adir.mkdir(parents=True, exist_ok=True)
    CLIPS.mkdir(parents=True, exist_ok=True)
    scenes_html, tweens = [], []
    t = 0.0
    for i, sc in enumerate(SCENES):
        mp3 = adir / f"s{i}.mp3"
        if not mp3.exists():
            asyncio.run(tts(sc["narration"][lang], voice, rate, mp3))
        adur = duration(mp3)
        kind = sc["kind"]
        if kind == "clip":
            src = RAW / sc["file"]
            cdur = duration(src)
            mend = sc["mend"] if sc["mend"] is not None else cdur
            span = mend - sc["mstart"]
            target = adur + 0.3
            rate_v = span / target
            clip_src = src
            if rate_v < 0.45:
                rate_v = 0.45
                needed = target * rate_v
                clip_src = CLIPS / f"{Path(sc['file']).stem}-s{i}-pad.mp4"
                if not clip_src.exists():
                    pad_clip(src, sc["mstart"] + needed, clip_src)
            elif rate_v > 1.7:
                rate_v = 1.7
            dur = target
            rel = clip_src.relative_to(PROJ).as_posix()
            scenes_html.append(
                f'<div class="clip vidwrap" id="w{i}" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="0">'
                f'<video id="v{i}" src="{rel}" muted playsinline '
                f'data-start="{t:.3f}" data-duration="{dur:.3f}" data-media-start="{sc["mstart"]:.2f}" '
                f'data-playback-rate="{rate_v:.3f}"></video></div>')
            if i % 2 == 0:
                cam = 'scale:1.13,x:12,y:-8'
                cam0 = 'scale:1.05,x:-12,y:8'
            else:
                cam = 'scale:1.13,x:-12,y:8'
                cam0 = 'scale:1.05,x:12,y:-8'
            tweens.append(f'tl.fromTo("#w{i}",{{{cam0}}},{{{cam},duration:{dur:.3f},ease:"none"}},{t:.3f});')
        elif kind == "title":
            dur = adur + 0.3
            words = " ".join(f'<span class="w">{w}</span>' for w in L["tagline_words"])
            scenes_html.append(f'''
<div class="scene clip" id="s{i}" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="1">
  <div class="blob" id="a-b1" style="width:420px;height:420px;left:-120px;top:-140px"></div>
  <div class="blob2" id="a-b2" style="width:300px;height:300px;right:-80px;bottom:-120px"></div>
  <div id="a-left" style="position:absolute;left:80px;top:150px">
    <div class="kick" id="a-kick">FITSCOUT</div>
    <h1 class="big">{words}</h1>
    <p class="sub" id="a-sub">{L["sub"]}</p>
    <div class="bar"><div class="barfill" id="a-bar"></div></div>
  </div>
  <div class="scorecard" id="a-card" style="position:absolute;right:80px;top:190px">
    <span class="num" id="a-num">0</span><span class="den">/10</span>
    <div class="fit">{L["fit"]}</div>
  </div>
</div>''')
            tweens.append(f'tl.fromTo("#a-b1",{{x:-60,y:0}},{{x:230,y:110,duration:{dur:.3f},ease:"none"}},{t:.3f});')
            tweens.append(f'tl.fromTo("#a-b2",{{x:50,y:30}},{{x:-210,y:-90,duration:{dur:.3f},ease:"none"}},{t:.3f});')
            tweens.append(f'tl.to("#a-left",{{y:-10,duration:{dur:.3f},ease:"sine.inOut"}},{t:.3f});')
            tweens.append(f'tl.fromTo("#a-kick",{{opacity:0,y:16}},{{opacity:1,y:0,duration:.5,ease:"power3.out"}},{t:.3f});')
            tweens.append(f'tl.fromTo("#s{i} .w",{{opacity:0,y:44}},{{opacity:1,y:0,duration:.7,ease:"power3.out",stagger:.22}},{t+0.25:.3f});')
            tweens.append(f'tl.fromTo("#a-card",{{opacity:0,x:60}},{{opacity:1,x:0,duration:.8,ease:"power3.out"}},{t+0.18*dur:.3f});')
            tweens.append(f'var ac = {{v:0}};tl.to(ac,{{v:8,duration:2.0,ease:"power2.out",onUpdate:function(){{document.getElementById("a-num").textContent=Math.round(ac.v);}}}},{t+0.22*dur:.3f});')
            tweens.append(f'tl.fromTo("#a-bar",{{scaleX:0}},{{scaleX:.83,duration:2.0,ease:"power2.out"}},{t+0.22*dur:.3f});')
            bob_rep = max(0, int((dur - 0.42 * dur) / 1.2) - 1)
            tweens.append(f'tl.to("#a-card",{{y:-14,duration:1.2,ease:"sine.inOut",yoyo:true,repeat:{bob_rep}}},{t+0.42*dur:.3f});')
            tweens.append(f'tl.to("#a-num",{{scale:1.06,duration:1.2,ease:"sine.inOut",yoyo:true,repeat:{bob_rep}}},{t+0.42*dur:.3f});')
            tweens.append(f'tl.fromTo("#a-sub",{{opacity:0,y:20}},{{opacity:1,y:0,duration:.6,ease:"power2.out"}},{t+0.60*dur:.3f});')
            tweens.append(f'tl.to("#a-sub",{{y:-6,duration:{max(0.5,0.36*dur):.3f},ease:"sine.inOut"}},{t+0.62*dur:.3f});')
        elif kind == "scoring":
            dur = adur + 0.3
            box_parts = [f'<div class="box b{j}"><div class="bt">{b}</div><div class="bs">{s}</div></div>' for j, (b, s) in enumerate(L["boxes"])]
            arrows = ['<div class="arrow ar0">→</div>', '<div class="arrow ar1">→</div>']
            boxes = box_parts[0] + arrows[0] + box_parts[1] + arrows[1] + box_parts[2]
            pills = "".join(f'<div class="pill {c} p{j}"><div class="pt">{a}</div><div class="ps">{b}</div></div>' for j, (a, b, c) in enumerate(L["outs"]))
            scenes_html.append(f'''
<div class="scene clip" id="s{i}" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="1">
  <div class="blob" id="g-b1" style="width:380px;height:380px;right:-100px;top:-120px"></div>
  <div class="blob2" id="g-b2" style="width:280px;height:280px;left:-90px;bottom:-110px"></div>
  <div id="g-inner" style="position:absolute;left:66px;top:110px"><div class="h2" id="g-h">{L["scoring_h"]}</div>
  <div class="boxrow" id="g-boxes">{boxes}</div>
  <div class="pillrow" id="g-pills">{pills}</div>
  <p class="note" id="g-note">{L["scoring_note"]}</p></div>
</div>''')
            tweens.append(f'tl.fromTo("#g-b1",{{x:60,y:0}},{{x:-240,y:130,duration:{dur:.3f},ease:"none"}},{t:.3f});')
            tweens.append(f'tl.fromTo("#g-b2",{{x:-50,y:50}},{{x:190,y:-110,duration:{dur:.3f},ease:"none"}},{t:.3f});')
            tweens.append(f'tl.to("#g-inner",{{y:-16,duration:{dur:.3f},ease:"sine.inOut"}},{t:.3f});')
            tweens.append(f'tl.fromTo("#g-h",{{opacity:0,y:24}},{{opacity:1,y:0,duration:.6,ease:"power3.out"}},{t:.3f});')
            for j, fr in enumerate((0.08, 0.30, 0.52)):
                at = t + fr * dur
                tweens.append(f'tl.fromTo("#g-boxes .b{j}",{{opacity:0,x:-46}},{{opacity:1,x:0,duration:.9,ease:"power3.out"}},{at:.3f});')
                rem = t + dur - at - 1.0
                rep = max(0, int(rem / 1.5) - 1)
                tweens.append(f'tl.to("#g-boxes .b{j}",{{y:-8,duration:1.5,ease:"sine.inOut",yoyo:true,repeat:{rep}}},{at+1.0:.3f});')
            for j, fr in enumerate((0.19, 0.41)):
                tweens.append(f'tl.fromTo("#g-boxes .ar{j}",{{opacity:0,x:-14}},{{opacity:1,x:0,duration:.5,ease:"power2.out"}},{t+fr*dur:.3f});')
                rem = dur - (fr + 0.06) * dur
                rep = max(0, int(rem / 0.9) - 1)
                tweens.append(f'tl.to("#g-boxes .ar{j}",{{x:16,duration:0.9,ease:"sine.inOut",yoyo:true,repeat:{rep}}},{t+(fr+0.06)*dur:.3f});')
            for j in range(3):
                at = t + (0.60 + j * 0.07) * dur
                tweens.append(f'tl.fromTo("#g-pills .p{j}",{{opacity:0,scale:.7}},{{opacity:1,scale:1,duration:.7,ease:"back.out(1.7)"}},{at:.3f});')
                rem = t + dur - at - 0.8
                rep = max(0, int(rem / 1.1) - 1)
                tweens.append(f'tl.to("#g-pills .p{j}",{{scale:1.035,duration:1.1,ease:"sine.inOut",yoyo:true,repeat:{rep}}},{at+0.8:.3f});')
            tweens.append(f'tl.fromTo("#g-note",{{opacity:0,y:16}},{{opacity:1,y:0,duration:.6,ease:"power2.out"}},{t+0.86*dur:.3f});')
        elif kind == "calibration":
            dur = adur + 0.3
            cards = "".join(
                f'<div class="card c{j}"><div class="accent {c}"></div><div class="num" id="h-num{j}" style="color:{"#1d42dc" if c=="blue" else "#d9a020" if c=="amber" else "#9a9daa"}">0</div>'
                f'<div class="lab">{lab}</div><div class="sc">{s}</div><div class="track"><div class="fill {c}" id="h-bar{j}"></div></div></div>'
                for j, (n, lab, s, c, frac) in enumerate(L["cards"]))
            scenes_html.append(f'''
<div class="scene clip" id="s{i}" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="1">
  <div class="blob" id="h-b1" style="width:380px;height:380px;left:-110px;top:-130px"></div>
  <div class="blob2" id="h-b2" style="width:290px;height:290px;right:-90px;bottom:-110px"></div>
  <div id="h-inner" style="position:absolute;left:66px;top:110px"><div class="h2" id="h-h">{L["calib_h"]}</div>
  <div class="cardrow" id="h-cards">{cards}</div>
  <p class="foot" id="h-foot">{L["calib_foot"]}</p></div>
</div>''')
            tweens.append(f'tl.fromTo("#h-b1",{{x:-40,y:20}},{{x:130,y:-50,duration:{dur:.3f},ease:"none"}},{t:.3f});')
            tweens.append(f'tl.fromTo("#h-b2",{{x:30,y:0}},{{x:-120,y:70,duration:{dur:.3f},ease:"none"}},{t:.3f});')
            tweens.append(f'tl.to("#h-inner",{{y:-8,duration:{dur:.3f},ease:"sine.inOut"}},{t:.3f});')
            tweens.append(f'tl.fromTo("#h-h",{{opacity:0,y:24}},{{opacity:1,y:0,duration:.6,ease:"power3.out"}},{t:.3f});')
            for j, (n, lab, s, c, frac) in enumerate(L["cards"]):
                at = t + (0.12 + j * 0.24) * dur
                tweens.append(f'tl.fromTo("#h-cards .c{j}",{{opacity:0,y:36}},{{opacity:1,y:0,duration:.8,ease:"power3.out"}},{at:.3f});')
                tweens.append(f'var hc{j} = {{v:0}};tl.to(hc{j},{{v:{n},duration:1.8,ease:"power2.out",onUpdate:function(){{document.getElementById("h-num{j}").textContent=Math.round(hc{j}.v);}}}},{at+0.15:.3f});')
                tweens.append(f'tl.fromTo("#h-bar{j}",{{scaleX:0}},{{scaleX:{frac},duration:1.8,ease:"power2.out"}},{at+0.15:.3f});')
                rem = t + dur - at - 1.0
                rep = max(0, int(rem / 1.6) - 1)
                tweens.append(f'tl.to("#h-cards .c{j}",{{y:-6,duration:1.6,ease:"sine.inOut",yoyo:true,repeat:{rep}}},{at+1.0:.3f});')
            tweens.append(f'tl.fromTo("#h-foot",{{opacity:0,y:16}},{{opacity:1,y:0,duration:.6,ease:"power2.out"}},{t+0.84*dur:.3f});')
        elif kind == "close":
            dur = adur + 0.4
            words = " ".join(f'<span class="w">{w}</span>' for w in L["tagline_words"])
            scenes_html.append(f'''
<div class="scene clip closebg" id="s{i}" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="1">
  <div class="blob" id="z-b1" style="width:460px;height:460px;left:-140px;top:-160px;background:rgba(66,100,255,.20)"></div>
  <div class="blob2" id="z-b2" style="width:340px;height:340px;right:-100px;bottom:-140px;background:rgba(217,160,32,.16)"></div>
  <div id="z-inner" style="position:absolute;left:0;right:0;top:170px;text-align:center">
    <div class="kick" id="z-kick" style="color:#8ea6ff">FITSCOUT</div>
    <h1 class="big" style="color:#fff">{words}</h1>
    <p class="sub" id="z-sub" style="color:#b9c3de">{L["close_sub"]}</p>
    <div><span class="urlpill" id="z-url">fitscout-simon.duckdns.org</span></div>
    <p class="stack" id="z-stack">FastAPI · Groq · Embeddings · Docker · AWS EC2</p>
    <p class="sub" id="z-thanks" style="color:#fff;font-weight:700;margin-top:34px">{L["thanks"]}</p>
  </div>
</div>''')
            tweens.append(f'tl.fromTo("#z-b1",{{x:-70,y:50}},{{x:220,y:-90,duration:{dur:.3f},ease:"none"}},{t:.3f});')
            tweens.append(f'tl.fromTo("#z-b2",{{x:60,y:0}},{{x:-230,y:120,duration:{dur:.3f},ease:"none"}},{t:.3f});')
            tweens.append(f'tl.to("#z-inner",{{y:-12,duration:{dur:.3f},ease:"sine.inOut"}},{t:.3f});')
            tweens.append(f'tl.fromTo("#s{i} .w",{{opacity:0,y:40}},{{opacity:1,y:0,duration:.7,ease:"power3.out",stagger:.28}},{t+0.15:.3f});')
            tweens.append(f'tl.fromTo("#z-sub",{{opacity:0,y:16}},{{opacity:1,y:0,duration:.5,ease:"power2.out"}},{t+0.28*dur:.3f});')
            tweens.append(f'tl.fromTo("#z-url",{{opacity:0,scale:.85}},{{opacity:1,scale:1,duration:.6,ease:"back.out(1.6)"}},{t+0.45*dur:.3f});')
            rem = dur - 0.45 * dur - 0.8
            rep = max(0, int(rem / 1.0) - 1)
            tweens.append(f'tl.to("#z-url",{{scale:1.04,duration:1.0,ease:"sine.inOut",yoyo:true,repeat:{rep}}},{t+0.45*dur+0.8:.3f});')
            tweens.append(f'tl.fromTo("#z-stack",{{opacity:0}},{{opacity:1,duration:.6}},{t+0.66*dur:.3f});')
            tweens.append(f'tl.fromTo("#z-thanks",{{opacity:0,y:14}},{{opacity:1,y:0,duration:.5,ease:"power2.out"}},{t+0.82*dur:.3f});')

        scenes_html.append(
            f'<audio class="clip" id="au{i}" src="assets/audio-{lang}/s{i}.mp3" '
            f'data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="3"></audio>')
        cap = sc.get("caption")
        if cap:
            scenes_html.append(
                f'<div class="clip cap" id="cap{i}" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="2">{cap[lang]}</div>')
            tweens.append(f'tl.fromTo("#cap{i}",{{opacity:0,y:26}},{{opacity:1,y:0,duration:.45,ease:"power3.out"}},{t+0.2:.3f});')
            tweens.append(f'tl.to("#cap{i}",{{y:-6,duration:{max(0.5,dur-1.15):.3f},ease:"none"}},{t+0.65:.3f});')
            tweens.append(f'tl.to("#cap{i}",{{opacity:0,duration:.35,ease:"power2.in"}},{t+dur-0.5:.3f});')
        print(f"[{lang}] scene {i} {kind} start={t:.1f} dur={dur:.1f} (audio {adur:.1f})")
        t += dur

    total = t
    tweens.append(f'tl.fromTo("#progfill",{{scaleX:0}},{{scaleX:1,duration:{total:.3f},ease:"none"}},0);')
    html = f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="UTF-8">
<script src="assets/lib/gsap.min.js"></script>
<style>{CSS}</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="1280" data-height="720" data-fps="30">
<div id="prog"><div id="progfill"></div></div>
{''.join(scenes_html)}
</div>
<script>
const tl = gsap.timeline({{paused: true}});
{chr(10).join(tweens)}
window.__timelines = window.__timelines || {{}};
window.__timelines["main"] = tl;
tl.seek(0);
</script>
</body>
</html>"""
    out = PROJ / f"index-{lang}.html"
    out.write_text(html, encoding="utf-8")
    script = HERE / f"SCRIPT-V3-{lang.upper()}.txt"
    lines = [f"FitScout demo v3 ({lang.upper()}) voice={voice} rate={rate}", ""]
    for i, sc in enumerate(SCENES):
        lines += [f"{i:02d}. {sc['kind']}", f"Narration: {sc['narration'][lang]}", ""]
    script.write_text("\n".join(lines), encoding="utf-8")
    print(f"[{lang}] wrote {out} total={total:.1f}s script={script}")


if __name__ == "__main__":
    for lang in ("en", "es"):
        build(lang)
