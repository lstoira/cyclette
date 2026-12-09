#!/usr/bin/env python3
"""Genera la voce dell'app (voce.m4a + voce.json) con la sintesi vocale del Mac.

La voce viene riprodotta con Web Audio invece che con la sintesi vocale di Safari,
che su iPhone ferma la musica. Uso: python3 tools/make_voice.py  (dalla cartella cyclette)
"""
import array, json, math, os, subprocess, tempfile, wave

VOICE = "Alice"
RATE = 22050
GAP = 0.25  # secondi di silenzio tra una clip e l'altra
BOOST = 2.8  # guadagno prima del limitatore (circa +9 dB)
CEIL = 0.97  # livello massimo dopo il limitatore


def louder(data):
    """Alza il volume e limita i picchi, cosi la voce si sente sopra la musica senza distorcere."""
    x = array.array("h", data)
    rel = math.exp(-1.0 / (0.08 * RATE))
    env, out = 0.0, array.array("h", bytes(len(x) * 2))
    for i, v in enumerate(x):
        a = abs(v) / 32768.0 * BOOST
        env = a if a > env else env * rel + a * (1 - rel)
        g = BOOST * (CEIL / env if env > CEIL else 1.0)
        y = v * g
        out[i] = int(max(-32767, min(32767, y)))
    return out.tobytes()

NUM = ["zero", "uno", "due", "tre", "quattro", "cinque", "sei", "sette", "otto", "nove", "dieci",
       "undici", "dodici", "tredici", "quattordici", "quindici", "sedici", "diciassette", "diciotto", "diciannove"]
TENS = {2: "venti", 3: "trenta", 4: "quaranta", 5: "cinquanta", 6: "sessanta", 7: "settanta", 8: "ottanta", 9: "novanta"}


def word(n):
    if n < 20:
        return NUM[n]
    if n < 100:
        t, u = divmod(n, 10)
        base = TENS[t]
        if u in (1, 8):
            base = base[:-1]
        return base + ("" if u == 0 else ("tré" if u == 3 else NUM[u]))
    if n < 200:
        return "cento" + ("" if n == 100 else word(n - 100))
    return str(n)


CLIPS = {
    "risc": "Riscaldamento", "lento": "Lento", "rec": "Recupero", "medio": "Medio",
    "salita": "Salita", "veloce": "Veloce", "sprint": "Sprint", "def": "Defaticamento",
    "secondi": "secondi", "minuti": "minuti", "unminuto": "un minuto", "e": "e",
    "pausa": "Pausa", "via": "Si riparte", "fine": "Allenamento finito. Bravo!",
    "ultimo": "Ultimo intervallo, forza!", "prova": "Prova voce. La musica dovrebbe abbassarsi e poi tornare.",
}
for n in range(1, 121):
    CLIPS["n%d" % n] = word(n)


def main():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    tmp = tempfile.mkdtemp()
    frames, index, pos = [], {}, 0
    silence = b"\x00\x00" * int(RATE * GAP)
    for key, text in CLIPS.items():
        wav = os.path.join(tmp, key + ".wav")
        subprocess.run(["say", "-v", VOICE, "-o", wav, "--data-format=LEI16@%d" % RATE, text], check=True)
        with wave.open(wav) as w:
            assert w.getnchannels() == 1 and w.getframerate() == RATE
            data = louder(w.readframes(w.getnframes()))
        n = len(data) // 2
        index[key] = [round(pos / RATE, 3), round(n / RATE, 3)]
        frames.append(data + silence)
        pos += n + len(silence) // 2
    full = os.path.join(tmp, "all.wav")
    with wave.open(full, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(b"".join(frames))
    subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "48000", full, os.path.join(here, "voce.m4a")], check=True)
    with open(os.path.join(here, "voce.json"), "w") as f:
        json.dump(index, f, separators=(",", ":"))
    print("clip:", len(index), "durata:", round(pos / RATE, 1), "s")


if __name__ == "__main__":
    main()
