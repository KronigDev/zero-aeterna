"""Has the sounds of the catalogue made by ElevenLabs. What exists is kept, so it can be run again at any time.

    python make.py <file with the API key> <folder for the raw recordings> [name ...]
"""
import concurrent.futures
import io
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

import numpy
import soundfile

from catalogue import DRY, SOUNDS

API = "https://api.elevenlabs.io/v1"
MODEL = "eleven_text_to_sound_v3"
RATE = 44100
spent = 0
lock = threading.Lock()


def request(key, path, body):
    global spent
    for attempt in range(5):
        call = urllib.request.Request(API + path, headers={"xi-api-key": key, "Content-Type": "application/json"}, data=json.dumps(body).encode())
        try:
            with urllib.request.urlopen(call, timeout=240) as answer:
                with lock:
                    spent += int(answer.headers.get("character-cost") or 0)
                return answer.read()
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503) or attempt == 4:
                raise RuntimeError(f"{error.code} {error.read().decode('utf-8', 'replace')[:300]}")
        except (urllib.error.URLError, TimeoutError):
            if attempt == 4:
                raise
        time.sleep(3 * 2 ** attempt)


def store(path, data, channels):
    samples = numpy.frombuffer(data, dtype="<i2").reshape(-1, channels)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    soundfile.write(path + ".part", samples, RATE, format="FLAC")
    os.replace(path + ".part", path)


def sound(key, folder, name, number):
    count, seconds, told, more = SOUNDS[name]
    text = told if isinstance(told, str) else told[number % len(told)]
    loops = more.get("cut") == "loop"
    body = {"text": text + (DRY if more.get("dry", True) and not loops else ", no music" if loops else ", clean recording"), "duration_seconds": seconds if loops else max(seconds + 0.3, 0.8), "loop": loops, "model_id": MODEL, "prompt_influence": 0.45}
    store(os.path.join(folder, f"{name}_{number + 1}.flac"), request(key, "/sound-generation?output_format=pcm_44100", body), 2)


def main():
    key, folder, *wanted = sys.argv[1:]
    key = open(key, encoding="utf-8").read().strip()
    jobs = [(name, i) for name, entry in SOUNDS.items() if not wanted or name in wanted for i in range(entry[0]) if not os.path.exists(os.path.join(folder, f"{name}_{i + 1}.flac"))]
    done = 0
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        running = {pool.submit(sound, key, folder, *job): job for job in jobs}
        for finished in concurrent.futures.as_completed(running):
            done += 1
            if finished.exception():
                print("FAILED", *running[finished], finished.exception(), flush=True)
            elif done % 40 == 0:
                print(f"{done} of {len(jobs)}, {spent} credits", flush=True)
    print(f"READY {done} of {len(jobs)}, {spent} credits")


if __name__ == "__main__":
    main()
