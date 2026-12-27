import asyncio, math, os, subprocess, wave, struct
from pathlib import Path
import edge_tts

OUT = Path("ap3d_3d_test.mp4")
TMP = Path("audio_work")
TMP.mkdir(exist_ok=True)
LINES = [
    ("female", "Mas, kamu tadi janji mau bantu beres-beres rumah."),
    ("male", "Aku tidak lupa. Aku sedang menyusun strategi."),
    ("female", "Strategi apa? Dari tadi kamu duduk saja."),
    ("male", "Aku sedang memastikan sapunya tidak kesepian."),
    ("female", "Mas! Itu bukan strategi, itu alasan."),
    ("male", "Baik, baik. Aku mulai sekarang. Tapi kamu temani, ya."),
]
VOICES = {"female": "id-ID-GadisNeural", "male": "id-ID-ArdiNeural"}

def run(args):
    subprocess.run(args, check=True)

def duration(path):
    value = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path)
    ], text=True)
    return float(value.strip())

def stamp(seconds):
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

async def main():
    segments, subtitles = [], []
    cursor = 0.0
    for i, (speaker, text) in enumerate(LINES, 1):
        path = TMP / f"line_{i}.mp3"
        await edge_tts.Communicate(text, VOICES[speaker]).save(str(path))
        length = duration(path)
        start = cursor
        end = min(29.5, start + length)
        subtitles.append((start, end, ("DIA: " if speaker == "female" else "AP: ") + text))
        padded = TMP / f"padded_{i}.mp3"
        run(["ffmpeg", "-y", "-i", str(path), "-af", "apad=pad_dur=0.28",
             "-t", str(length + 0.28), "-c:a", "libmp3lame", str(padded)])
        segments.append(padded)
        cursor += length + 0.42

    concat = TMP / "concat.txt"
    concat.write_text("\n".join(f"file '{p.resolve()}'" for p in segments), encoding="utf-8")
    dialogue = TMP / "dialogue.wav"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
         "-ar", "24000", "-ac", "1", str(dialogue)])

    srt = TMP / "subtitles.srt"
    srt.write_text("\n\n".join(
        f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}"
        for i, (a, b, text) in enumerate(subtitles, 1)
    ), encoding="utf-8")

    # Create a quiet, original instrumental bed locally (no downloaded music).
    music = TMP / "music.wav"
    rate, total = 24000, 30
    notes = [261.63, 329.63, 392.00, 329.63, 293.66, 349.23, 440.00, 349.23]
    with wave.open(str(music), "w") as wav:
        wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(rate)
        data = bytearray()
        for n in range(rate * total):
            t = n / rate
            f = notes[int(t / 3.75) % len(notes)]
            fade = min(1.0, t / 1.2, (total - t) / 1.5)
            v = (math.sin(2 * math.pi * f * t) * 0.6 +
                 math.sin(2 * math.pi * f * 0.5 * t) * 0.25)
            data.extend(struct.pack("<h", int(32767 * 0.045 * max(0, fade) * v)))
        wav.writeframes(data)

    final = TMP / "final.mp4"
    run(["ffmpeg", "-y", "-i", str(OUT), "-i", str(dialogue), "-i", str(music),
         "-filter_complex",
         "[1:a]apad=pad_dur=30,atrim=0:30[voice];"
         "[2:a]volume=0.20[music];"
         "[voice][music]amix=inputs=2:duration=first:dropout_transition=2[a]",
         "-vf", f"subtitles={srt}:force_style='FontName=DejaVu Sans,FontSize=22,Outline=2,Shadow=1,Alignment=2,MarginV=80'",
         "-map", "0:v:0", "-map", "[a]", "-t", "30",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
         "-movflags", "+faststart", str(final)])
    final.replace(OUT)
    print("AUDIO_SUBTITLES_ADDED=1")

if __name__ == "__main__":
    asyncio.run(main())
