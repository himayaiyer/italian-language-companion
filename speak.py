#!/usr/bin/env python3
"""
Language companion: turn a written dialogue into audio with ElevenLabs.

Commands
  python speak.py voices                       List the voices on your account
  python speak.py dialogue dialogues/x.json    Voice a two-speaker dialogue
  python speak.py say "Ciao!" --voice "Name"   Voice a single message (voice notes, stories)

Your API key is read from the ELEVENLABS_API_KEY environment variable.
Never put the key in this file or paste it into a chat.

Only uses the Python standard library. If ffmpeg is installed, the lines are
joined with short pauses; otherwise they are joined directly.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.elevenlabs.io/v1"
MODEL = "eleven_multilingual_v2"  # handles Italian, Tamil and many other languages
OUT_DIR = Path("output")


def api_key():
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        sys.exit("Set ELEVENLABS_API_KEY first, e.g.  export ELEVENLABS_API_KEY=...")
    return key


def request(method, path, body=None, accept="application/json"):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        API + path,
        data=data,
        method=method,
        headers={
            "xi-api-key": api_key(),
            "Content-Type": "application/json",
            "Accept": accept,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs error {e.code}: {e.read().decode(errors='replace')}")


def list_voices():
    return json.loads(request("GET", "/voices"))["voices"]


def resolve_voice(name_or_id, voices):
    for v in voices:
        if name_or_id in (v["voice_id"], v["name"]):
            return v["voice_id"]
    # allow partial, case-insensitive name matches, e.g. "rachel"
    for v in voices:
        if name_or_id.lower() in v["name"].lower():
            return v["voice_id"]
    sys.exit(f'No voice called "{name_or_id}". Run: python speak.py voices')


def tts(text, voice_id, speed=1.0):
    body = {
        "text": text,
        "model_id": MODEL,
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75, "speed": speed},
    }
    return request(
        "POST",
        f"/text-to-speech/{voice_id}?output_format=mp3_44100_128",
        body,
        accept="audio/mpeg",
    )


def join_mp3(parts, out_path, pause_seconds=0.7):
    """Join MP3 clips. With ffmpeg: add a pause between lines. Without: plain join."""
    if not shutil.which("ffmpeg"):
        with open(out_path, "wb") as f:
            for p in parts:
                f.write(Path(p).read_bytes())
        return
    with tempfile.TemporaryDirectory() as tmp:
        silence = Path(tmp) / "silence.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
             "-i", "anullsrc=r=44100:cl=mono", "-t", str(pause_seconds),
             "-b:a", "128k", str(silence)],
            check=True,
        )
        listfile = Path(tmp) / "list.txt"
        lines = []
        for p in parts:
            lines.append(f"file '{Path(p).resolve()}'")
            lines.append(f"file '{silence.resolve()}'")
        listfile.write_text("\n".join(lines))
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
             "-i", str(listfile), "-c:a", "libmp3lame", "-b:a", "128k", str(out_path)],
            check=True,
        )


def load_dialogue(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    for field in ("title", "speakers", "lines"):
        if field not in d:
            sys.exit(f"{path} is missing '{field}'. See dialogues/example_bar.json")
    for i, line in enumerate(d["lines"], 1):
        if line.get("speaker") not in d["speakers"]:
            sys.exit(f"Line {i}: speaker '{line.get('speaker')}' isn't listed in 'speakers'")
        if not line.get("text"):
            sys.exit(f"Line {i} has no text")
    return d


def write_transcript(d, out_path):
    rows = [f"# {d['title']}", ""]
    if d.get("level"):
        rows += [f"Level: {d['level']}", ""]
    for line in d["lines"]:
        rows.append(f"**{line['speaker']}:** {line['text']}")
        if line.get("english"):
            rows.append(f"  _{line['english']}_")
        rows.append("")
    if d.get("vocabulary"):
        rows += ["## Vocabulary", ""]
        rows += [f"- **{w['word']}**: {w['meaning']}" for w in d["vocabulary"]]
    Path(out_path).write_text("\n".join(rows), encoding="utf-8")


def cmd_voices(_args):
    for v in list_voices():
        labels = v.get("labels") or {}
        extra = ", ".join(f"{k}: {val}" for k, val in labels.items() if val)
        print(f"{v['name']:<28} {v['voice_id']}  {extra}")


def cmd_dialogue(args):
    d = load_dialogue(args.file)
    slug = Path(args.file).stem
    OUT_DIR.mkdir(exist_ok=True)
    write_transcript(d, OUT_DIR / f"{slug}.md")

    if args.dry_run:
        print(f"Dialogue OK: {len(d['lines'])} lines, speakers {list(d['speakers'])}")
        print(f"Characters to voice: {sum(len(l['text']) for l in d['lines'])}")
        print(f"Transcript written to {OUT_DIR / (slug + '.md')}")
        return

    voices = list_voices()
    voice_ids = {s: resolve_voice(v, voices) for s, v in d["speakers"].items()}
    speed = float(d.get("speed", args.speed))

    with tempfile.TemporaryDirectory() as tmp:
        parts = []
        for i, line in enumerate(d["lines"], 1):
            print(f"Voicing line {i}/{len(d['lines'])} ({line['speaker']})...")
            clip = Path(tmp) / f"{i:03}.mp3"
            clip.write_bytes(tts(line["text"], voice_ids[line["speaker"]], speed))
            parts.append(clip)
        out = OUT_DIR / f"{slug}.mp3"
        join_mp3(parts, out)
    print(f"Done: {out}  and transcript {OUT_DIR / (slug + '.md')}")


def cmd_say(args):
    voices = list_voices()
    voice_id = resolve_voice(args.voice, voices)
    OUT_DIR.mkdir(exist_ok=True)
    out = OUT_DIR / f"{args.name}.mp3"
    out.write_bytes(tts(args.text, voice_id, args.speed))
    print(f"Done: {out}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("voices", help="list voices on your account").set_defaults(func=cmd_voices)

    pd = sub.add_parser("dialogue", help="voice a dialogue JSON file")
    pd.add_argument("file")
    pd.add_argument("--speed", type=float, default=0.85, help="0.7 to 1.2; slower helps beginners")
    pd.add_argument("--dry-run", action="store_true", help="check the file and write the transcript, no API calls")
    pd.set_defaults(func=cmd_dialogue)

    ps = sub.add_parser("say", help="voice a single message")
    ps.add_argument("text")
    ps.add_argument("--voice", required=True, help="voice name or id, e.g. your cloned voice")
    ps.add_argument("--name", default="voice_note", help="output file name")
    ps.add_argument("--speed", type=float, default=1.0)
    ps.set_defaults(func=cmd_say)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
