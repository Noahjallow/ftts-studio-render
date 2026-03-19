#!/usr/bin/env python3
"""
Microsoft Neural TTS Studio
────────────────────────────
Vereisten:  pip install flask edge-tts pyttsx3
Starten:    python3 tts_studio.py
Browser:    http://localhost:7860
"""

from flask import Flask, request, send_file, Response, jsonify
import edge_tts, asyncio, hashlib, os, tempfile, re, json, pyttsx3
from datetime import datetime
from pathlib import Path

app = Flask(__name__)

# ── Mappen ────────────────────────────────────────────────────
CACHE_DIR   = Path(tempfile.gettempdir()) / "tts_studio_cache"
OPSLAG_DIR  = Path("/tmp/tts_studio_mp3")
CACHE_DIR.mkdir(exist_ok=True)
OPSLAG_DIR.mkdir(exist_ok=True)

# ── Stemmenlijst ──────────────────────────────────────────────
STEMMEN = [
    # Nederlands
    {"code": "nl-NL-FennaNeural",    "label": "Fenna",    "taal": "Nederlands", "geslacht": "♀"},
    {"code": "nl-NL-ColetteNeural",  "label": "Colette",  "taal": "Nederlands", "geslacht": "♀"},
    {"code": "nl-NL-MaartenNeural",  "label": "Maarten",  "taal": "Nederlands", "geslacht": "♂"},
    {"code": "nl-BE-DenaNeural",     "label": "Dena",     "taal": "Vlaams",     "geslacht": "♀"},
    {"code": "nl-BE-ArnaudNeural",   "label": "Arnaud",   "taal": "Vlaams",     "geslacht": "♂"},
    # Engels
    {"code": "en-US-JennyNeural",    "label": "Jenny",    "taal": "Engels (VS)","geslacht": "♀"},
    {"code": "en-US-GuyNeural",      "label": "Guy",      "taal": "Engels (VS)","geslacht": "♂"},
    {"code": "en-US-AriaNeural",     "label": "Aria",     "taal": "Engels (VS)","geslacht": "♀"},
    {"code": "en-US-DavisNeural",    "label": "Davis",    "taal": "Engels (VS)","geslacht": "♂"},
    {"code": "en-US-SaraNeural",     "label": "Sara",     "taal": "Engels (VS)","geslacht": "♀"},
    {"code": "en-US-TonyNeural",     "label": "Tony",     "taal": "Engels (VS)","geslacht": "♂"},
    {"code": "en-US-NancyNeural",    "label": "Nancy",    "taal": "Engels (VS)","geslacht": "♀"},
    {"code": "en-GB-SoniaNeural",    "label": "Sonia",    "taal": "Engels (VK)","geslacht": "♀"},
    {"code": "en-GB-RyanNeural",     "label": "Ryan",     "taal": "Engels (VK)","geslacht": "♂"},
    {"code": "en-GB-EmmaNeural",     "label": "Emma",     "taal": "Engels (VK)","geslacht": "♀"},
    {"code": "en-GB-LibbyNeural",    "label": "Libby",    "taal": "Engels (VK)","geslacht": "♀"},
    # Frans
    {"code": "fr-FR-DeniseNeural",   "label": "Denise",   "taal": "Frans",      "geslacht": "♀"},
    {"code": "fr-FR-HenriNeural",    "label": "Henri",    "taal": "Frans",      "geslacht": "♂"},
    {"code": "fr-FR-AlainNeural",    "label": "Alain",    "taal": "Frans",      "geslacht": "♂"},
    {"code": "fr-FR-CelesteNeural",  "label": "Celeste",  "taal": "Frans",      "geslacht": "♀"},
    {"code": "fr-BE-CharlineNeural", "label": "Charline", "taal": "Frans (BE)", "geslacht": "♀"},
    # Duits
    {"code": "de-DE-KatjaNeural",    "label": "Katja",    "taal": "Duits",      "geslacht": "♀"},
    {"code": "de-DE-ConradNeural",   "label": "Conrad",   "taal": "Duits",      "geslacht": "♂"},
    {"code": "de-DE-AmalaNeural",    "label": "Amala",    "taal": "Duits",      "geslacht": "♀"},
    {"code": "de-DE-BerndNeural",    "label": "Bernd",    "taal": "Duits",      "geslacht": "♂"},
    {"code": "de-DE-ChristophNeural","label": "Christoph","taal": "Duits",      "geslacht": "♂"},
    {"code": "de-DE-ElkeNeural",     "label": "Elke",     "taal": "Duits",      "geslacht": "♀"},
    {"code": "de-DE-GiselaNeural",   "label": "Gisela",   "taal": "Duits",      "geslacht": "♀"},
    {"code": "de-DE-KillianNeural",  "label": "Killian",  "taal": "Duits",      "geslacht": "♂"},
    {"code": "de-DE-LouisaNeural",   "label": "Louisa",   "taal": "Duits",      "geslacht": "♀"},
    # Spaans
    {"code": "es-ES-ElviraNeural",   "label": "Elvira",   "taal": "Spaans",     "geslacht": "♀"},
    {"code": "es-ES-AlvaroNeural",   "label": "Alvaro",   "taal": "Spaans",     "geslacht": "♂"},
    {"code": "es-ES-XimenaNeural",  "label": "Ximena",   "taal": "Spaans",     "geslacht": "♀"},
    {"code": "es-MX-DaliaNeural",    "label": "Dalia",    "taal": "Spaans (MX)","geslacht": "♀"},
    {"code": "es-MX-JorgeNeural",    "label": "Jorge",    "taal": "Spaans (MX)","geslacht": "♂"},
    # Italiaans
    {"code": "it-IT-ElsaNeural",      "label": "Elsa",     "taal": "Italiaans",  "geslacht": "♀"},
    {"code": "it-IT-DiegoNeural",    "label": "Diego",    "taal": "Italiaans",  "geslacht": "♂"},
    {"code": "it-IT-FabiolaNeural",  "label": "Fabiola",  "taal": "Italiaans",  "geslacht": "♀"},
    {"code": "it-IT-GiuseppeNeural", "label": "Giuseppe", "taal": "Italiaans",  "geslacht": "♂"},
    # Portugees
    {"code": "pt-BR-FranciscaNeural","label": "Francisca","taal": "Portugees (BR)","geslacht": "♀"},
    {"code": "pt-BR-AntonioNeural",  "label": "Antonio",  "taal": "Portugees (BR)","geslacht": "♂"},
    {"code": "pt-PT-RaquelNeural",   "label": "Raquel",   "taal": "Portugees (PT)","geslacht": "♀"},
    # Pools
    {"code": "pl-PL-ZofiaNeural",    "label": "Zofia",    "taal": "Pools",      "geslacht": "♀"},
    {"code": "pl-PL-JakubNeural",    "label": "Jakub",    "taal": "Pools",      "geslacht": "♂"},
    # Roemeens
    {"code": "ro-RO-AlinaNeural",     "label": "Alina",    "taal": "Roemeens",   "geslacht": "♀"},
    {"code": "ro-RO-EmilNeural",     "label": "Emil",     "taal": "Roemeens",   "geslacht": "♂"},
    # Russisch
    {"code": "ru-RU-DariyaNeural",   "label": "Dariya",   "taal": "Russisch",   "geslacht": "♀"},
    {"code": "ru-RU-DmitryNeural",   "label": "Dmitry",   "taal": "Russisch",   "geslacht": "♂"},
    # Chinees
    {"code": "zh-CN-XiaoxiaoNeural", "label": "Xiaoxiao", "taal": "Chinees (Mandarijn)", "geslacht": "♀"},
    {"code": "zh-CN-YunyangNeural",  "label": "Yunyang",  "taal": "Chinees (Mandarijn)", "geslacht": "♂"},
    {"code": "zh-CN-XiaochenNeural", "label": "Xiaochen", "taal": "Chinees (Mandarijn)", "geslacht": "♀"},
    {"code": "zh-CN-YunxiNeural",    "label": "Yunxi",    "taal": "Chinees (Mandarijn)", "geslacht": "♂"},
    # Japans
    {"code": "ja-JP-NanamiNeural",   "label": "Nanami",   "taal": "Japans",     "geslacht": "♀"},
    {"code": "ja-JP-KeitaNeural",    "label": "Keita",    "taal": "Japans",     "geslacht": "♂"},
    # Koreaans
    {"code": "ko-KR-SunHiNeural",    "label": "SunHi",    "taal": "Koreaans",   "geslacht": "♀"},
    {"code": "ko-KR-InJoonNeural",   "label": "InJoon",   "taal": "Koreaans",   "geslacht": "♂"},
    # Arabisch
    {"code": "ar-SA-ZariyahNeural",  "label": "Zariyah",  "taal": "Arabisch",   "geslacht": "♀"},
    # Hindi
    {"code": "hi-IN-MadhurNeural",   "label": "Madhur",   "taal": "Hindi",      "geslacht": "♂"},
    {"code": "hi-IN-SwaraNeural",    "label": "Swara",    "taal": "Hindi",      "geslacht": "♀"},
    # Turks
    {"code": "tr-TR-EmelNeural",     "label": "Emel",     "taal": "Turks",      "geslacht": "♀"},
    {"code": "tr-TR-AhmetNeural",    "label": "Ahmet",    "taal": "Turks",      "geslacht": "♂"},
]

# ── TTS kern ──────────────────────────────────────────────────
def reinig(tekst: str) -> str:
    """Verwijder tekens die TTS in de war brengen."""
    vervang = {
        "°C":" graden Celsius","°F":" graden Fahrenheit","°":" graden",
        "%":" procent","+":" plus ","&":" en ","→":" naar ","←":" ",
        "–":", ","—":", ","/": " of ","...":" ","bv.":"bijvoorbeeld",
        "enz.":"enzovoort","nl.":"namelijk",
    }
    for oud, nieuw in vervang.items():
        tekst = tekst.replace(oud, nieuw)
    tekst = re.sub(r'[^\w\s,.:!?()\'-]', ' ', tekst)
    return re.sub(r'\s+', ' ', tekst).strip()

def genereer_mp3(tekst: str, stem: str, snelheid: str, toonhoogte: str) -> Path | None:
    """Genereer MP3 via edge-tts of fallback pyttsx3, cached op hash."""
    schoon  = reinig(tekst)
    sleutel = hashlib.md5(f"{stem}|{snelheid}|{toonhoogte}|{schoon}".encode()).hexdigest()
    pad     = CACHE_DIR / f"{sleutel}.mp3"
    if not pad.exists():
        # Probeer eerst edge-tts
        try:
            async def _gen():
                communicate = edge_tts.Communicate(schoon, stem, rate=snelheid, pitch=toonhoogte)
                await asyncio.wait_for(communicate.save(str(pad)), timeout=15.0)
            asyncio.run(_gen())
            print(f"[TTS success] edge-tts werkt met {stem}")
            return pad if pad.exists() else None
        except Exception as e:
            print(f"[TTS edge-tts failed] {e}")
            # Fallback naar pyttsx3
            try:
                import pyttsx3
                engine = pyttsx3.init()
                
                # Snelheid aanpassen (rate)
                rate = engine.getProperty('rate')
                snelheid_num = int(snelheid.replace('%', '').replace('+', '').replace('-', ''))
                engine.setProperty('rate', rate + (snelheid_num * 2))
                
                # Sla op als MP3 via temp file
                temp_file = CACHE_DIR / f"temp_{sleutel}.wav"
                engine.save_to_file(schoon, str(temp_file))
                engine.runAndWait()
                
                # Converteer WAV naar MP3 (simpele copy voor nu)
                if temp_file.exists():
                    temp_file.rename(pad)
                    print(f"[TTS fallback] pyttsx3 succes met {stem}")
                    return pad
                else:
                    return None
            except Exception as e2:
                print(f"[TTS fallback failed] {e2}")
                return None
    return pad if pad.exists() else None

# ── Routes ────────────────────────────────────────────────────
@app.route("/")
def index():
    return HTML

@app.route("/api/stemmen")
def api_stemmen():
    return jsonify(STEMMEN)

@app.route("/api/tts")
def api_tts():
    tekst     = request.args.get("t", "").strip()
    stem      = request.args.get("s", "nl-NL-FennaNeural")
    snelheid  = request.args.get("r", "+0%")   # rate:  -50% tot +50%
    toonhoogte= request.args.get("p", "+0Hz")  # pitch: -50Hz tot +50Hz
    if not tekst:
        return Response("Geen tekst", status=400)
    
    # Fix rate parameter - remove extra spaces
    snelheid = snelheid.replace(" ", "")
    toonhoogte = toonhoogte.replace(" ", "")
    
    # Valideer stem
    geldige_codes = {s["code"] for s in STEMMEN}
    if stem not in geldige_codes:
        stem = "nl-NL-FennaNeural"
    
    # Validate rate and pitch format
    if not snelheid.endswith("%"):
        snelheid = "+0%"
    if not toonhoogte.endswith("Hz"):
        toonhoogte = "+0Hz"
    
    pad = genereer_mp3(tekst, stem, snelheid, toonhoogte)
    if pad is None:
        return Response("TTS mislukt. Gebruik Fenna stem of probeer opnieuw.", status=503)
    return send_file(str(pad), mimetype="audio/mpeg", as_attachment=False)

@app.route("/api/opslaan", methods=["POST"])
def api_opslaan():
    """Sla MP3 op in ~/TTS_Studio_MP3/ met aangepaste bestandsnaam."""
    data      = request.json or {}
    tekst     = data.get("tekst", "").strip()
    stem      = data.get("stem", "nl-NL-FennaNeural")
    snelheid  = data.get("snelheid", "+0%")
    toonhoogte= data.get("toonhoogte", "+0Hz")
    naam      = data.get("naam", "").strip()
    if not tekst:
        return jsonify({"fout": "Geen tekst"}), 400
    pad = genereer_mp3(tekst, stem, snelheid, toonhoogte)
    if pad is None:
        return jsonify({"fout": "TTS generatie mislukt"}), 503
    # Bepaal bestandsnaam
    if not naam:
        naam = re.sub(r'[^\w\s-]', '', tekst[:40]).strip().replace(' ', '_')
        naam = naam or "tts_audio"
    ts       = datetime.now().strftime("%Y%m%d_%H%M%S")
    doel_pad = OPSLAG_DIR / f"{naam}_{ts}.mp3"
    import shutil
    shutil.copy2(str(pad), str(doel_pad))
    return jsonify({"pad": str(doel_pad), "naam": doel_pad.name})

@app.route("/api/download")
def api_download():
    """Stuur MP3 als download naar browser."""
    tekst     = request.args.get("t", "").strip()
    stem      = request.args.get("s", "nl-NL-FennaNeural")
    snelheid  = request.args.get("r", "+0%")
    toonhoogte= request.args.get("p", "+0Hz")
    naam      = request.args.get("n", "tts_audio")
    if not tekst:
        return Response("Geen tekst", status=400)
    pad = genereer_mp3(tekst, stem, snelheid, toonhoogte)
    if pad is None:
        return Response("TTS mislukt", status=503)
    return send_file(str(pad), mimetype="audio/mpeg",
                     as_attachment=True, download_name=f"{naam}.mp3")

@app.route("/api/audio_status")
def audio_status():
    return Response('{"klaar":true}', mimetype="application/json")

# ── HTML ──────────────────────────────────────────────────────
HTML = """<!DOCTYPE html>
<html lang="nl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Microsoft Neural TTS Studio</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Syne:wght@400;600;800&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0;padding:0}
:root{
  --bg:#08090d;--surface:#0f1117;--panel:#161820;--border:#2a2d3a;
  --accent:#7c3aed;--accent2:#06b6d4;--glow:#7c3aed66;
  --text:#e8eaf0;--muted:#6b7280;--success:#10b981;--warn:#f59e0b;
}
html{scroll-behavior:smooth}
body{background:var(--bg);color:var(--text);font-family:'Syne',sans-serif;min-height:100vh;
  background-image:radial-gradient(ellipse 80% 50% at 50% -20%,#7c3aed22,transparent);
}
/* ── HEADER ── */
header{
  display:flex;align-items:center;justify-content:space-between;
  padding:18px 32px;border-bottom:1px solid var(--border);
  background:linear-gradient(180deg,#0f111788,transparent);backdrop-filter:blur(12px);
  position:sticky;top:0;z-index:100;
}
.logo{display:flex;align-items:center;gap:10px}
.logo-icon{width:34px;height:34px;background:linear-gradient(135deg,var(--accent),var(--accent2));
  border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:1.1rem}
.logo-text{font-size:1.1rem;font-weight:800;letter-spacing:-.02em}
.logo-text span{color:var(--accent2)}
.badge{background:var(--accent);color:#fff;font-family:'Space Mono',monospace;
  font-size:.65rem;padding:3px 8px;border-radius:4px;letter-spacing:.05em}

/* ── MAIN LAYOUT ── */
main{max-width:960px;margin:0 auto;padding:40px 24px;display:flex;flex-direction:column;gap:24px}

/* ── PANELS ── */
.panel{background:var(--panel);border:1px solid var(--border);border-radius:16px;padding:28px;
  transition:border-color .2s}
.panel:focus-within{border-color:var(--accent)44}
.panel-title{font-size:.7rem;font-family:'Space Mono',monospace;letter-spacing:.15em;
  color:var(--accent2);text-transform:uppercase;margin-bottom:16px;display:flex;
  align-items:center;gap:8px}
.panel-title::before{content:'';width:18px;height:2px;background:var(--accent2)}

/* ── TEXTAREA ── */
textarea{
  width:100%;background:#0a0b10;border:1px solid var(--border);border-radius:10px;
  color:var(--text);font-family:'Syne',sans-serif;font-size:1rem;line-height:1.7;
  padding:16px;resize:vertical;min-height:140px;outline:none;transition:border-color .2s;
}
textarea::placeholder{color:var(--muted)}
textarea:focus{border-color:var(--accent)88}
.tekst-info{display:flex;justify-content:space-between;margin-top:8px;
  font-family:'Space Mono',monospace;font-size:.72rem;color:var(--muted)}

/* ── STEM GRID ── */
.taal-sectie{margin-bottom:16px}
.taal-label{font-size:.7rem;font-family:'Space Mono',monospace;color:var(--muted);
  letter-spacing:.1em;margin-bottom:8px}
.stem-grid{display:flex;flex-wrap:wrap;gap:8px}
.stem-btn{
  background:var(--surface);border:1px solid var(--border);border-radius:8px;
  padding:8px 14px;cursor:pointer;transition:.15s;color:var(--text);font-family:'Syne',sans-serif;
  font-size:.85rem;display:flex;align-items:center;gap:6px;white-space:nowrap;
}
.stem-btn:hover{border-color:var(--accent)88;background:#13141c}
.stem-btn.actief{border-color:var(--accent);background:#7c3aed18;color:#c4b5fd}
.stem-btn .geslacht{font-size:.75rem;opacity:.7}

/* ── SLIDERS ── */
.slider-rij{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-top:4px}
@media(max-width:560px){.slider-rij{grid-template-columns:1fr}}
.slider-wrap label{display:flex;justify-content:space-between;font-size:.8rem;
  color:var(--muted);margin-bottom:8px;font-family:'Space Mono',monospace}
.slider-wrap label span{color:var(--accent2);font-weight:700}
input[type=range]{
  width:100%;accent-color:var(--accent);height:4px;
  background:var(--border);border-radius:4px;outline:none;cursor:pointer;
}

/* ── ACTIE KNOPPEN ── */
.acties{display:flex;flex-wrap:wrap;gap:10px;margin-top:20px}
.btn{
  border:none;border-radius:10px;padding:13px 24px;font-family:'Syne',sans-serif;
  font-size:.9rem;font-weight:600;cursor:pointer;transition:.2s;
  display:flex;align-items:center;gap:8px;
}
.btn-speel{background:linear-gradient(135deg,var(--accent),#5b21b6);color:#fff;
  box-shadow:0 0 24px var(--glow)}
.btn-speel:hover{transform:translateY(-1px);box-shadow:0 0 36px var(--glow)}
.btn-speel:active{transform:translateY(0)}
.btn-stop{background:#7f1d1d44;border:1px solid #ef444444;color:#fca5a5}
.btn-stop:hover{background:#7f1d1d66}
.btn-opslaan{background:var(--success)22;border:1px solid var(--success)44;color:#6ee7b7}
.btn-opslaan:hover{background:var(--success)33}
.btn-dl{background:var(--accent2)22;border:1px solid var(--accent2)44;color:#67e8f9}
.btn-dl:hover{background:var(--accent2)33}
.btn:disabled{opacity:.4;cursor:not-allowed;transform:none!important}

/* ── AUDIO PLAYER ── */
#player-wrap{
  background:#0a0b10;border:1px solid var(--border);border-radius:12px;
  padding:20px;display:none;align-items:center;gap:16px;
}
#player-wrap.zichtbaar{display:flex}
.waveform{flex:1;height:48px;position:relative;overflow:hidden;border-radius:6px;
  background:#13141c;cursor:pointer}
.wave-bars{display:flex;align-items:center;justify-content:center;gap:2px;height:100%;padding:4px 8px}
.bar{width:3px;border-radius:2px;background:var(--accent);opacity:.5;
  animation:wave 1.2s ease-in-out infinite;transform-origin:bottom}
.bar:nth-child(2n){animation-delay:.1s;background:var(--accent2)}
.bar:nth-child(3n){animation-delay:.2s}
.bar:nth-child(4n){animation-delay:.3s}
@keyframes wave{0%,100%{transform:scaleY(.3)}50%{transform:scaleY(1)}}
#player-wrap:not(.speelt) .bar{animation:none;transform:scaleY(.3)}
.tijdstip{font-family:'Space Mono',monospace;font-size:.75rem;color:var(--muted);min-width:90px;text-align:right}

/* ── STATUS ── */
#status{font-family:'Space Mono',monospace;font-size:.75rem;min-height:20px;padding:4px 0;
  transition:color .3s}
#status.laden{color:var(--warn)}
#status.klaar{color:var(--success)}
#status.fout{color:#f87171}

/* ── GESCHIEDENIS ── */
#geschiedenis-lijst{display:flex;flex-direction:column;gap:10px;max-height:320px;overflow-y:auto}
#geschiedenis-lijst:empty::after{content:'Nog geen audio gegenereerd';
  color:var(--muted);font-size:.85rem;font-style:italic}
.gesch-item{
  background:var(--surface);border:1px solid var(--border);border-radius:10px;
  padding:14px 16px;display:flex;align-items:center;gap:12px;
}
.gesch-item .tekst-preview{flex:1;font-size:.85rem;color:var(--text);
  overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.gesch-item .meta{font-family:'Space Mono',monospace;font-size:.7rem;
  color:var(--muted);white-space:nowrap}
.gesch-btn{background:none;border:1px solid var(--border);border-radius:6px;
  padding:5px 10px;font-size:.75rem;cursor:pointer;color:var(--muted);transition:.15s}
.gesch-btn:hover{border-color:var(--accent)88;color:var(--text)}

/* ── OPGESLAGEN MAP ── */
.map-info{display:flex;align-items:center;gap:10px;background:#0a0b10;
  border:1px dashed var(--border);border-radius:8px;padding:12px 16px;
  font-family:'Space Mono',monospace;font-size:.78rem;color:var(--muted)}
.map-info span{color:var(--accent2)}

/* ── SCROLL ── */
#geschiedenis-lijst::-webkit-scrollbar{width:4px}
#geschiedenis-lijst::-webkit-scrollbar-track{background:transparent}
#geschiedenis-lijst::-webkit-scrollbar-thumb{background:var(--border);border-radius:2px}
</style>
</head>
<body>

<header>
  <div class="logo">
    <div class="logo-icon">🎙️</div>
    <div class="logo-text">Neural TTS <span>Studio</span></div>
  </div>
  <div class="badge">MICROSOFT EDGE TTS</div>
</header>

<main>

  <!-- TEKST INPUT -->
  <div class="panel">
    <div class="panel-title">Tekst invoer</div>
    <textarea id="invoer" placeholder="Typ of plak hier je tekst..."></textarea>
    <div class="tekst-info">
      <span id="teller">0 tekens</span>
      <span id="status"></span>
    </div>
  </div>

  <!-- STEM KEUZE -->
  <div class="panel">
    <div class="panel-title">Stem kiezen</div>
    <div id="stemmen-container"></div>
  </div>

  <!-- INSTELLINGEN -->
  <div class="panel">
    <div class="panel-title">Instellingen</div>
    <div class="slider-rij">
      <div class="slider-wrap">
        <label>Snelheid <span id="snelheid-val">Normaal</span></label>
        <input type="range" id="snelheid" min="-50" max="50" value="0" step="5">
      </div>
      <div class="slider-wrap">
        <label>Toonhoogte <span id="toonhoogte-val">Normaal</span></label>
        <input type="range" id="toonhoogte" min="-20" max="20" value="0" step="2">
      </div>
    </div>

    <!-- PLAYER -->
    <div id="player-wrap" style="margin-top:20px">
      <div class="waveform" onclick="toggleSpeel()">
        <div class="wave-bars" id="wave-bars"></div>
      </div>
      <div class="tijdstip" id="tijdstip">0:00 / 0:00</div>
    </div>

    <!-- KNOPPEN -->
    <div class="acties">
      <button class="btn btn-speel" onclick="speel()" id="btn-speel">
        ▶ Voorlezen
      </button>
      <button class="btn btn-stop" onclick="stop()" id="btn-stop" disabled>
        ■ Stop
      </button>
      <button class="btn btn-dl" onclick="download()" id="btn-dl" disabled>
        ↓ Download MP3
      </button>
      <button class="btn btn-opslaan" onclick="opslaanDisk()" id="btn-opslaan" disabled>
        💾 Opslaan op schijf
      </button>
    </div>
  </div>

  <!-- GESCHIEDENIS -->
  <div class="panel">
    <div class="panel-title">Geschiedenis</div>
    <div id="geschiedenis-lijst"></div>
    <div class="map-info" style="margin-top:16px">
      📁 Opgeslagen bestanden:
      <span id="opslag-pad">~/TTS_Studio_MP3/</span>
    </div>
  </div>

</main>

<audio id="audio-el"></audio>

<script>
// ── STATE ──────────────────────────────────────────────────────
let huidigeStem = 'nl-NL-FennaNeural';
let huidigUrl   = null;
let huidigTekst = '';
let speelt      = false;
const geschiedenis = [];

// ── AUDIO ELEMENT ─────────────────────────────────────────────
const audio = document.getElementById('audio-el');
audio.addEventListener('timeupdate', () => {
  const h = t => {const m=Math.floor(t/60);return `${m}:${String(Math.floor(t%60)).padStart(2,'0')}`};
  document.getElementById('tijdstip').textContent = `${h(audio.currentTime)} / ${h(audio.duration||0)}`;
});
audio.addEventListener('ended', () => {
  speelt = false;
  document.getElementById('player-wrap').classList.remove('speelt');
});
audio.addEventListener('play',  () => { speelt=true;  document.getElementById('player-wrap').classList.add('speelt'); });
audio.addEventListener('pause', () => { speelt=false; document.getElementById('player-wrap').classList.remove('speelt'); });

// ── WAVE BARS ─────────────────────────────────────────────────
(function buildWave(){
  const c = document.getElementById('wave-bars');
  const hoogtes = [20,35,55,42,65,80,58,72,45,88,60,75,50,68,40,78,55,85,48,70,38,82,52,65,44,76,58,90,45,72];
  hoogtes.forEach(h => {
    const b = document.createElement('div');
    b.className = 'bar';
    b.style.height = h + '%';
    c.appendChild(b);
  });
})();

// ── STEM KEUZE ────────────────────────────────────────────────
fetch('/api/stemmen').then(r=>r.json()).then(stemmen => {
  const container = document.getElementById('stemmen-container');
  // Groepeer per taal
  const talen = {};
  stemmen.forEach(s => {
    if (!talen[s.taal]) talen[s.taal] = [];
    talen[s.taal].push(s);
  });
  Object.entries(talen).forEach(([taal, lijst]) => {
    const sectie = document.createElement('div');
    sectie.className = 'taal-sectie';
    sectie.innerHTML = `<div class="taal-label">${taal}</div><div class="stem-grid" id="grid-${taal.replace(/\\s/g,'_')}"></div>`;
    container.appendChild(sectie);
    const grid = sectie.querySelector('.stem-grid');
    lijst.forEach(s => {
      const btn = document.createElement('button');
      btn.className = 'stem-btn' + (s.code === huidigeStem ? ' actief' : '');
      btn.dataset.code = s.code;
      btn.innerHTML = `<span class="geslacht">${s.geslacht}</span> ${s.label}`;
      btn.title = s.code;
      btn.onclick = () => kiesStem(s.code);
      grid.appendChild(btn);
    });
  });
});

function kiesStem(code) {
  huidigeStem = code;
  document.querySelectorAll('.stem-btn').forEach(b => {
    b.classList.toggle('actief', b.dataset.code === code);
  });
}

// ── SLIDERS ───────────────────────────────────────────────────
document.getElementById('snelheid').addEventListener('input', function() {
  const v = parseInt(this.value);
  document.getElementById('snelheid-val').textContent =
    v === 0 ? 'Normaal' : v > 0 ? `+${v}% sneller` : `${Math.abs(v)}% trager`;
});
document.getElementById('toonhoogte').addEventListener('input', function() {
  const v = parseInt(this.value);
  document.getElementById('toonhoogte-val').textContent =
    v === 0 ? 'Normaal' : v > 0 ? `+${v}Hz hoger` : `${Math.abs(v)}Hz lager`;
});

// ── TEKST TELLER ──────────────────────────────────────────────
document.getElementById('invoer').addEventListener('input', function() {
  document.getElementById('teller').textContent = `${this.value.length} tekens`;
});

// ── HELPERS ───────────────────────────────────────────────────
function setStatus(tekst, type) {
  const el = document.getElementById('status');
  el.textContent = tekst;
  el.className = type || '';
}
function buildUrl(tekst) {
  const r = parseInt(document.getElementById('snelheid').value);
  const p = parseInt(document.getElementById('toonhoogte').value);
  return `/api/tts?t=${encodeURIComponent(tekst)}&s=${huidigeStem}&r=${r>=0?'+':''}${r}%25&p=${p>=0?'+':''}${p}Hz`;
}

// ── SPELEN ────────────────────────────────────────────────────
async function speel() {
  const tekst = document.getElementById('invoer').value.trim();
  if (!tekst) { setStatus('Voer eerst tekst in', 'fout'); return; }

  setStatus('Genereren via Microsoft Neural TTS...', 'laden');
  document.getElementById('btn-speel').disabled = true;

  huidigTekst = tekst;
  huidigUrl   = buildUrl(tekst);

  try {
    const resp = await fetch(huidigUrl);
    if (!resp.ok) throw new Error('Server fout: ' + resp.status);

    audio.src = huidigUrl;
    await audio.play();

    document.getElementById('player-wrap').classList.add('zichtbaar');
    document.getElementById('btn-stop').disabled    = false;
    document.getElementById('btn-dl').disabled      = false;
    document.getElementById('btn-opslaan').disabled = false;

    setStatus('▶ Speelt: ' + huidigeStem.split('-').pop(), 'klaar');
    voegToeGeschiedenis(tekst);
  } catch(e) {
    setStatus('Fout: ' + e.message + ' (internet nodig!)', 'fout');
  } finally {
    document.getElementById('btn-speel').disabled = false;
  }
}

function stop() {
  audio.pause();
  audio.currentTime = 0;
  setStatus('Gestopt', '');
}
function toggleSpeel() {
  audio.paused ? audio.play() : audio.pause();
}

// ── DOWNLOAD ─────────────────────────────────────────────────
function download() {
  if (!huidigTekst) return;
  const r = parseInt(document.getElementById('snelheid').value);
  const p = parseInt(document.getElementById('toonhoogte').value);
  const naam = huidigTekst.slice(0, 30).replace(/[^a-zA-Z0-9 ]/g, '').trim().replace(/ /g,'_') || 'audio';
  const url = `/api/download?t=${encodeURIComponent(huidigTekst)}&s=${huidigeStem}&r=${r>=0?'+':''}${r}%25&p=${p>=0?'+':''}${p}Hz&n=${encodeURIComponent(naam)}`;
  const a = document.createElement('a'); a.href=url; a.click();
  setStatus('MP3 wordt gedownload...', 'klaar');
}

// ── OPSLAAN OP SCHIJF ─────────────────────────────────────────
async function opslaanDisk() {
  if (!huidigTekst) return;
  const r = parseInt(document.getElementById('snelheid').value);
  const p = parseInt(document.getElementById('toonhoogte').value);
  setStatus('Opslaan op schijf...', 'laden');
  try {
    const resp = await fetch('/api/opslaan', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        tekst: huidigTekst, stem: huidigeStem,
        snelheid: `${r>=0?'+':''}${r}%`,
        toonhoogte: `${p>=0?'+':''}${p}Hz`,
      })
    });
    const data = await resp.json();
    if (data.fout) throw new Error(data.fout);
    document.getElementById('opslag-pad').textContent = data.pad;
    setStatus('Opgeslagen: ' + data.naam, 'klaar');
  } catch(e) {
    setStatus('Opslaan mislukt: ' + e.message, 'fout');
  }
}

// ── GESCHIEDENIS ──────────────────────────────────────────────
function voegToeGeschiedenis(tekst) {
  const item = { tekst, stem: huidigeStem, url: huidigUrl, tijd: new Date() };
  geschiedenis.unshift(item);
  if (geschiedenis.length > 20) geschiedenis.pop();
  renderGeschiedenis();
}
function renderGeschiedenis() {
  const lijst = document.getElementById('geschiedenis-lijst');
  lijst.innerHTML = '';
  geschiedenis.forEach((item, i) => {
    const el = document.createElement('div');
    el.className = 'gesch-item';
    const stemNaam = item.stem.split('-').pop().replace('Neural','');
    el.innerHTML = `
      <div class="tekst-preview">${item.tekst}</div>
      <div class="meta">${stemNaam} · ${item.tijd.toLocaleTimeString('nl',{hour:'2-digit',minute:'2-digit'})}</div>
      <button class="gesch-btn" onclick="speelUitGeschiedenis(${i})">▶</button>
    `;
    lijst.appendChild(el);
  });
}
function speelUitGeschiedenis(i) {
  const item = geschiedenis[i];
  document.getElementById('invoer').value = item.tekst;
  huidigeStem = item.stem;
  kiesStem(item.stem);
  document.getElementById('teller').textContent = `${item.tekst.length} tekens`;
  speel();
}

// ── ENTER SHORTCUT ────────────────────────────────────────────
document.getElementById('invoer').addEventListener('keydown', e => {
  if (e.ctrlKey && e.key === 'Enter') speel();
});
</script>
</body>
</html>"""

if __name__ == "__main__":
    print("╔══════════════════════════════════════════╗")
    print("║   Microsoft Neural TTS Studio           ║")
    print("╚══════════════════════════════════════════╝")
    print(f"→ Open: http://localhost:7860")
    print(f"→ MP3 opslag: {OPSLAG_DIR} (tijdelijk op HuggingFace)")
    try:
        import edge_tts
        print("✓ edge-tts beschikbaar")
    except ImportError:
        print("⚠  pip install edge-tts")
    app.run(host="0.0.0.0", port=7860, debug=False)
