"""Split the user-supplied robotvoz.mp3 into the five narration lines (audio/ext_vo{k}.wav)."""
import wave

import numpy as np

SR = 44100
# (start, end) in seconds within robotvoz.wav, found with ffmpeg silencedetect (-40 dB).
# Lines with two sentences keep both parts joined by a tightened pause.
LINES = {
    1: [(0.00, 5.69)],
    2: [(6.17, 8.22), (8.84, 12.04)],
    3: [(12.51, 16.79)],
    4: [(17.29, 20.34), (20.78, 22.64)],
    5: [(23.00, 24.77), (25.14, 27.34)],
}
GAP = 0.3

with wave.open("audio/robotvoz.wav") as w:
    src = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)

for k, parts in LINES.items():
    chunks = []
    for i, (a, b) in enumerate(parts):
        if i:
            chunks.append(np.zeros(int(GAP * SR), np.int16))
        chunks.append(src[int(a * SR):int(b * SR)])
    out = np.concatenate(chunks)
    with wave.open(f"audio/ext_vo{k}.wav", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(out.tobytes())
    print(k, round(len(out) / SR, 2))
