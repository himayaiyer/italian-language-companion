# Italian language companion

I'm learning Italian, and the hardest part for a beginner is hearing real
conversations at a level you can actually follow. This little tool turns a short
dialogue into an audio episode: two ElevenLabs voices act it out, and you get an
MP3 for the commute plus a read-along transcript with translations and vocabulary.

I built it with Codex as a weekend project, and I use Codex to write each new
dialogue at my level.

## What it does

- `voices`: lists the ElevenLabs voices on your account
- `dialogue`: voices a two-speaker dialogue from a JSON file and saves
  `output/<name>.mp3` and `output/<name>.md` (transcript, English, vocabulary)
- `say`: speaks a single line or short message in any voice, including a cloned one
- `--dry-run`: shows the transcript and how many characters an episode will use,
  before spending any of your monthly allowance

Python standard library only. ffmpeg is optional and adds natural pauses between lines.

## Setup

```
export ELEVENLABS_API_KEY=your-key-here   # never commit your key
python3 speak.py voices
```

Pick two voices that sound good in Italian and put their names in the `speakers`
section of a dialogue file.

## Make an episode

```
python3 speak.py dialogue dialogues/example_bar.json --dry-run   # check, no cost
python3 speak.py dialogue dialogues/example_bar.json             # make the MP3
```

## New episodes with Codex

Paste this into Codex in this folder, changing the topic:

> Write a new Italian dialogue as a JSON file in `dialogues/`, following the exact
> format of `dialogues/example_bar.json`.
> Topic: **[e.g. buying a train ticket]**.
> Level: A1-A2 beginner. Short sentences, mostly present tense, everyday words.
> 8 to 12 lines between two speakers, an English translation on every line,
> and 5 to 8 useful vocabulary items. Use the same two voice names as the example.
> Then run `python3 speak.py dialogue <file> --dry-run`, show me the transcript,
> and wait for my OK before running it without `--dry-run`.

## Ideas for what's next

- Spaced repetition: resurface vocabulary from past episodes in new dialogues
- Slower "learner" speed for first listens, natural speed for the second
- Voice notes in your own cloned voice, for practising with family
