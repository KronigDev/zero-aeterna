"""Has all lines of speech.py spoken by ElevenLabs, cuts them and writes the list for the game. What exists is kept.

    python speak.py <file with the API key> <folder for the raw recordings> <game/audio/voices> [language ...]
"""
import concurrent.futures
import json
import os
import sys

import numpy as np
import soundfile

import make
from speech import FEMALE, MALE, SPEECH, TONES

RATE = 44100


def words(line, woman):
    forms = line.split("|")
    return forms[-1] if woman else forms[0]


def finish(source, target):
    """Cut silence, make equally loud."""
    from refine import ears, high_pass, levels
    sound, _ = soundfile.read(source, always_2d=True)
    sound = high_pass(sound, 80)
    level = levels(sound[:, 0])
    loud = np.nonzero(level > -32)[0]
    sound = sound[max(loud[0] * 256 - 900, 0) : (loud[-1] + 1) * 256 + 2500, :1]
    sound[-1500:] *= np.linspace(1, 0, len(sound[-1500:]))[:, None]
    sound = sound * (0.2 / max(ears(sound[:, 0]), 1e-6))
    sound = np.where(np.abs(sound) > 0.6, np.sign(sound) * (0.6 + 0.29 * np.tanh((np.abs(sound) - 0.6) / 0.29)), sound)
    soundfile.write(target, sound, RATE, format="WAV", subtype="PCM_16")
    return len(sound) / RATE


def main():
    key, raw, folder, *wanted = sys.argv[1:]
    key = open(key, encoding="utf-8").read().strip()
    os.makedirs(folder, exist_ok=True)
    jobs, listed = [], {}
    for language, facts in SPEECH.items():
        entry = listed[language] = {"male": [], "female": [], "cries": {}}
        for body, voices in (("male", MALE), ("female", FEMALE)):
            for person in facts[body]:
                said = {}
                for occasion, lines in facts["lines"].items():
                    for i, line in enumerate(lines):
                        name = f"{language}_{person.lower()}_{occasion}_{i + 1}"
                        said.setdefault(occasion, []).append(name + ".wav")
                        jobs.append((name, language, voices[person], occasion, words(line, body == "female"), facts["code"]))
                entry[body].append(said)
        for civ, lines in facts.get("cries", {}).items():
            for i, line in enumerate(lines):
                name = f"{language}_cry_{civ}_{i + 1}"
                entry["cries"].setdefault(civ, []).append(name + ".wav")
                jobs.append((name, language, MALE[facts["male"][0]], "attack", line, facts["code"]))

    def say(job):
        name, _, voice, occasion, text, code = job
        source = os.path.join(raw, name + ".mp3")
        if not os.path.exists(source):
            body = {"text": f"{TONES[occasion]} {text}", "model_id": "eleven_v4", "language_code": code, "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}}
            os.makedirs(raw, exist_ok=True)
            data = make.request(key, f"/text-to-speech/{voice}?output_format=mp3_44100_192", body)
            with open(source, "wb") as f:
                f.write(data)
        return name, finish(source, os.path.join(folder, name + ".wav"))

    long, failed = [], []
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for answer in [pool.submit(say, job) for job in jobs if not wanted or job[1] in wanted]:
            try:
                name, seconds = answer.result()
                if not 0.2 < seconds < 2.6:
                    long.append(f"{name} {seconds:.1f}s")
            except Exception as error:
                failed.append(str(error))
    with open(os.path.join(folder, "voices.json"), "w", encoding="utf8", newline="\n") as f:
        json.dump(listed, f, ensure_ascii=False, indent=0)
    if failed:
        print(len(failed), "FAILED, the first:", failed[0])
    print(len(jobs), "lines,", make.spent, "credits; odd length:", ", ".join(long) or "none")


if __name__ == "__main__":
    main()
