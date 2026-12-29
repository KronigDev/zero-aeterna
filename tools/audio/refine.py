"""Turns the raw recordings into the files of the game: cut, cleaned and equally loud. Also writes the list of all sounds.

    python refine.py <folder with raw recordings> <game/audio/sounds> [--pictures <file>] [name ...]
"""
import json
import os
import sys

import numpy as np
import soundfile

from catalogue import KINDS, NAMES, OWN, SOUNDS

RATE = 44100
STEP = 256                                               # samples of one measurement


def levels(mono):
    """Loudness over time, in decibels below the loudest moment."""
    count = max(len(mono) // STEP, 1)
    power = np.sqrt(np.mean(mono[: count * STEP].reshape(count, STEP) ** 2, axis=1) + 1e-12)
    power = np.convolve(np.pad(power, 1, mode="edge"), [0.25, 0.5, 0.25], "valid")
    return 20 * np.log10(power / power.max())


def strokes(level):
    """Where something hits: the sound becomes much louder within a moment."""
    found = []
    for i in range(1, len(level)):
        before = level[max(i - 5, 0) : i].min()
        if level[i] > -11 and level[i] - before > 9 and (not found or i - found[-1] > 12):
            found.append(i)
    return found


def high_pass(sound, frequency):
    """Takes away what is too deep for loudspeakers, with a filter in the spectrum."""
    spectrum = np.fft.rfft(sound, axis=0)
    f = np.fft.rfftfreq(len(sound), 1 / RATE)
    gain = 1 / (1 + (frequency / np.maximum(f, 1e-3)) ** 4)
    return np.fft.irfft(spectrum * gain[:, None], len(sound), axis=0)


def denoise(sound):
    """Takes away steady hiss: what every frequency still has in the quietest moments."""
    size, hop = 1024, 256
    padded = np.pad(sound, (size, size))
    window = np.hanning(size + 1)[:-1]
    count = (len(padded) - size) // hop + 1
    frames = np.stack([padded[i * hop : i * hop + size] * window for i in range(count)])
    spectrum = np.fft.rfft(frames, axis=1)
    strength = np.abs(spectrum)
    inside = strength[size // hop : -size // hop] if count > 3 * size // hop else strength
    hiss = np.percentile(inside, 12, axis=0) * 1.9
    gain = np.clip(1 - (hiss / np.maximum(strength, 1e-9)) ** 1.5, 0.06, 1)
    gain[1:-1] = (gain[:-2] + 2 * gain[1:-1] + gain[2:]) / 4
    clean = np.fft.irfft(spectrum * gain, size, axis=1) * window
    result = np.zeros(len(padded))
    for i in range(count):
        result[i * hop : i * hop + size] += clean[i]
    return result[size:-size] / 1.5


def ears(sound):
    """Loudness as people hear it: low tones count little, 2 to 5 kHz most."""
    f = np.fft.rfftfreq(len(sound), 1 / RATE)
    f2 = f**2
    weight = 12194**2 * f2**2 / ((f2 + 20.6**2) * np.sqrt((f2 + 107.7**2) * (f2 + 737.9**2)) * (f2 + 12194**2) + 1e-9) * 1.2589
    heard = np.fft.irfft(np.fft.rfft(sound) * weight, len(sound))
    window = int(RATE * 0.12)
    if len(heard) <= window:
        return float(np.sqrt(np.mean(heard**2)))
    total = np.cumsum(np.insert(heard**2, 0, 0.0))
    return float(np.sqrt(np.max(total[window:] - total[:-window]) / window))


def refine(path, more):
    sound, rate = soundfile.read(path, always_2d=True)
    assert rate == RATE, path
    sound = high_pass(sound, 45)
    loops = more.get("cut") == "loop"
    noise = -99.0
    if not loops:
        sound = sound.mean(axis=1, keepdims=True)
        single = more.get("cut", "one") == "one"
        level = levels(sound[:, 0])
        noise = float(np.percentile(level[: max(int(len(level) * 0.95), 1)], 15))
        if single:
            sound = denoise(sound[:, 0])[:, None]
            level = levels(sound[:, 0])
        loud = np.nonzero(level > -34)[0]
        begin = loud[0]
        end = np.nonzero(level > (-36 if single else -42))[0][-1] + 1
        if single:
            hits = strokes(level)
            if len(hits) > 1:                            # only the first stroke counts
                first, second = hits[0], hits[1]
                end = min(end, first + int(np.argmin(level[first:second])) + 1)
        sound = sound[max(begin * STEP - 200, 0) : end * STEP]
        rise, fall = min(120, len(sound)), min(int(RATE * 0.06), len(sound) // 3)
        sound[:rise] *= np.linspace(0, 1, rise)[:, None]
        sound[-fall:] *= (np.linspace(1, 0, fall) ** 2)[:, None]
    heard = max(ears(sound[:, i]) for i in range(sound.shape[1])) if not loops else float(np.mean([np.sqrt(np.mean(sound[:, i] ** 2)) for i in range(sound.shape[1])])) * 2.2
    sound = sound * (0.2 / max(heard, 1e-6))
    # Peaks are bent softly instead of cutting everything down to them.
    top = 0.89
    sound = np.where(np.abs(sound) > 0.6, np.sign(sound) * (0.6 + (top - 0.6) * np.tanh((np.abs(sound) - 0.6) / (top - 0.6))), sound)
    return sound, len(strokes(levels(sound[:, 0]))), noise


def picture(entries, path):
    """Spectrograms of all sounds to find odd ones."""
    from PIL import Image, ImageDraw
    wide, high, columns = 150, 84, 12
    sheet = Image.new("RGB", (columns * wide, (len(entries) + columns - 1) // columns * (high + 14)), "black")
    draw = ImageDraw.Draw(sheet)
    for i, (name, sound) in enumerate(entries):
        mono = sound.mean(axis=1)
        mono = np.pad(mono, (0, max(0, 2048 - len(mono))))
        starts = np.linspace(0, len(mono) - 1024, wide - 4).astype(int)
        spectrum = np.abs(np.fft.rfft(np.stack([mono[s : s + 1024] * np.hanning(1024) for s in starts]), axis=1))
        rows = np.geomspace(2, 480, high).astype(int)
        shades = np.clip((20 * np.log10(spectrum[:, rows].T[::-1] + 1e-4) + 45) / 75, 0, 1)
        colour = np.stack([shades, shades**2, np.sqrt(shades) * (1 - shades)], axis=2)
        x, y = i % columns * wide, i // columns * (high + 14)
        sheet.paste(Image.fromarray((colour * 255).astype(np.uint8)), (x, y + 14))
        draw.text((x + 2, y + 1), f"{name} {len(sound) / RATE:.1f}s", fill="white")
    sheet.save(path)


def main():
    raw, folder, *rest = sys.argv[1:]
    paper = rest.pop(rest.index("--pictures") + 1) if "--pictures" in rest else None
    wanted = [r for r in rest if r != "--pictures"]
    os.makedirs(folder, exist_ok=True)
    groups, drawn, odd = {}, [], []
    for name, (count, seconds, _, more) in SOUNDS.items():
        files = []
        for number in range(1, count + 1):
            source = os.path.join(raw, f"{name}_{number}.flac")
            if not os.path.exists(source):
                continue
            loops = more.get("cut") == "loop"
            # Long ones are pressed, short ones have to start without delay.
            file = f"{name}_{number}" + (".ogg" if loops else ".wav")
            files.append(file)
            if wanted and name not in wanted:
                continue
            sound, hits, noise = refine(source, more)
            if len(sound) < RATE * 0.09 or more.get("cut", "one") == "one" and (hits > 1 or noise > -30):
                odd.append(f"{name}_{number} ({len(sound) / RATE:.2f} s, {hits} strokes, noise {noise:.0f})")
            target = os.path.join(folder, file)
            if loops:
                with soundfile.SoundFile(target, "w", RATE, sound.shape[1], format="OGG", subtype="VORBIS", compression_level=0.45) as f:
                    for at in range(0, len(sound), 4096):    # the library crashes with everything at once
                        f.write(sound[at : at + 4096])
            else:
                soundfile.write(target, sound, RATE, format="WAV", subtype="PCM_16")
            drawn.append((f"{name}_{number}", sound))
        if files:
            facts = {"files": files, "loud": more.get("loud", 1.0)}
            facts.update({key: more[key] for key in ("flat", "far", "most", "pitch") if key in more})
            groups[name] = facts
    if not wanted:
        kept = {file for facts in groups.values() for file in facts["files"]}
        for file in os.listdir(folder):
            if file.endswith((".wav", ".ogg")) and file not in kept:
                os.remove(os.path.join(folder, file))
    with open(os.path.join(os.path.dirname(os.path.abspath(folder)), "sounds.json"), "w", encoding="utf8", newline="\n") as f:
        json.dump({"groups": groups, "names": NAMES, "kinds": KINDS, "own": OWN}, f, ensure_ascii=False, indent=0)
    if paper:
        picture(drawn, paper)
    print(len(groups), "groups", sum(len(g["files"]) for g in groups.values()), "files; odd:", ", ".join(odd) or "none")


if __name__ == "__main__":
    main()
