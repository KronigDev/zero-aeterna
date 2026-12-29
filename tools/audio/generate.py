"""Creates music and sound effects with ElevenLabs. Existing files are kept, so the script can be run again at any time.

    python generate.py <file with the API key> <game/audio> [name ...]
"""
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://api.elevenlabs.io/v1"
MUSIC_MODEL, SOUND_MODEL = "music_v2_5", "eleven_text_to_sound_v3"

GREEK = "ancient Greek ensemble with kithara lyre, aulos double reed pipe, frame drums, finger cymbals and soft wordless male choir, Dorian mode, real acoustic instruments recorded in a warm stone hall"
# name: (seconds, description)
MUSIC = {
    "music/hellenic_peace_1": (150, f"Calm instrumental underscore for building a sunlit ancient Greek town in a strategy game. {GREEK}. Gentle walking tempo 78 bpm, memorable lyrical melody, hopeful and pastoral, plenty of space, no modern drums, no synthesizers, ends softly."),
}
# name: (seconds, loops, description)
SOUNDS = {
    "sounds/ambient_day_mediterranean": (22, True, "Mediterranean countryside on a warm summer day: cicadas, distant songbirds, light wind in olive trees, no people, no music, seamless ambience"),
    "sounds/ambient_shore": (20, True, "Gentle small sea waves rolling onto a sandy beach, close and calm, soft foam, seamless ambience, no birds, no music"),
    "sounds/sword_hit_1": (0.8, False, "Single iron sword striking a bronze shield, close, sharp metallic clang with short ring, dry"),
    "sounds/wood_chop_1": (0.7, False, "Single axe chop into a thick tree trunk, close, dry woody thud with small splinters"),
    "sounds/building_placed": (1.6, False, "Heavy stone block set down on the ground with a short dusty rumble and a wooden creak, satisfying, for placing a building in a strategy game"),
}


def request(key, path, body=None):
    headers = {"xi-api-key": key, "Content-Type": "application/json"}
    call = urllib.request.Request(API + path, headers=headers, data=json.dumps(body).encode() if body else None)
    try:
        with urllib.request.urlopen(call, timeout=280) as answer:
            return answer.read()
    except urllib.error.HTTPError as error:
        raise SystemExit(f"{path}: {error.code} {error.read().decode('utf-8', 'replace')[:400]}")


def used(key):
    s = json.loads(request(key, "/user/subscription"))
    return s["character_count"], s["character_limit"]


def main():
    key, folder, *wanted = sys.argv[1:]
    key = open(key, encoding="utf-8").read().strip()
    for name, entry in {**MUSIC, **SOUNDS}.items():
        path = os.path.join(folder, name + ".mp3")
        if os.path.exists(path) or wanted and name not in wanted:
            continue
        before, _ = used(key)
        if name in MUSIC:
            seconds, prompt = entry
            data = request(key, "/music?output_format=mp3_44100_192", {"prompt": prompt, "music_length_ms": seconds * 1000, "model_id": MUSIC_MODEL, "force_instrumental": True})
        else:
            seconds, loop, prompt = entry
            data = request(key, "/sound-generation?output_format=mp3_44100_192", {"text": prompt, "duration_seconds": seconds, "loop": loop, "model_id": SOUND_MODEL, "prompt_influence": 0.5})
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        after, limit = used(key)
        print(f"AUDIO {name}: {seconds} s, {len(data) // 1024} KB, {after - before} credits, {limit - after} left", flush=True)


main()
