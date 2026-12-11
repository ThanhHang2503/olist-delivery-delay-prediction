"""Create local Vietnamese narration with the Valtec ONNX SM speaker."""

import argparse
import json
import re
import subprocess
import sys
import wave

import numpy as np

from render_demo import BUILD, CUES, ffmpeg_binary, write_cues

VOICE = BUILD / "voice"
SAMPLE_RATE = 24000
READ_AS = {
    "Brazil": "Bra xin",
    "Olist": "Ô lít",
    "CSV": "xê ét vê",
    "VND": "đồng Việt Nam",
    "OSRM": "ô ét rờ em",
    "GHTK": "Giao Hàng Tiết Kiệm",
}


def phonemes(texts, config):
    program = """
const fs = require('node:fs');
const g2p = require(process.argv[1]);
const {texts, symbols, lang} = JSON.parse(fs.readFileSync(0, 'utf8'));
const results = texts.map(text => g2p.addBlanks(g2p.textToPhonemes(text, symbols, lang), lang));
process.stdout.write(JSON.stringify(results));
"""
    result = subprocess.run(
        ["node", "-e", program, str(VOICE / "vietnamese_g2p.js")],
        input=json.dumps({"texts": texts, "symbols": config["symbol_to_id"], "lang": config["language_id_map"]["VI"]}),
        encoding="utf-8", capture_output=True, check=True,
    )
    return json.loads(result.stdout)


def voiced_sentences(text):
    for spelling, reading in READ_AS.items():
        text = re.sub(rf"\b{spelling}\b", reading, text)
    text = text.replace("-", " ")
    return re.split(r"(?<=[.!?])\s+", text)


def infer(phones, sessions, speaker, random):
    encoder, duration, flow, decoder = sessions
    ids = np.asarray([phones["phonemes"]], dtype=np.int64)
    length = ids.shape[1]
    encoded, mean, log_sigma, mask, voice = encoder.run(None, {
        "phone_ids": ids, "phone_lengths": np.array([length], dtype=np.int64),
        "tone_ids": np.asarray([phones["tones"]], dtype=np.int64),
        "language_ids": np.asarray([phones["languages"]], dtype=np.int64),
        "bert": np.zeros((1, 1024, length), dtype=np.float32),
        "ja_bert": np.zeros((1, 768, length), dtype=np.float32),
        "speaker_id": np.array([speaker], dtype=np.int64),
    })
    (log_width,) = duration.run(None, {"x": encoded, "x_mask": mask, "g": voice})
    repeats = np.ceil(np.exp(log_width) * mask).reshape(-1).astype(int)
    if not 0 < repeats.sum() < 4000:
        raise ValueError("Generated speech duration is outside the supported range.")
    mean = np.repeat(mean, repeats, axis=2)
    deviation = np.exp(np.repeat(log_sigma, repeats, axis=2))
    noise = random.uniform(-.57, .57, mean.shape).astype(np.float32)
    (latent,) = flow.run(None, {
        "z_p": mean + deviation * noise, "y_mask": np.ones((1, 1, mean.shape[2]), dtype=np.float32), "g": voice,
    })
    (sound,) = decoder.run(None, {"z": latent, "g": voice})
    return sound.reshape(-1)


def trim(samples):
    active = np.flatnonzero(abs(samples) > .01)
    if not len(active):
        raise ValueError("A speech fragment is silent.")
    return samples[max(0, active[0] - 1200):active[-1] + 1800]


def fit(samples, seconds, binary):
    limit = (seconds - .25) * SAMPLE_RATE
    if len(samples) > limit:
        tempo = len(samples) / limit * 1.02
        result = subprocess.run([binary, "-v", "error", "-f", "f32le", "-ar", str(SAMPLE_RATE),
                                 "-ac", "1", "-i", "pipe:0", "-af", f"atempo={tempo:.6f}",
                                 "-f", "f32le", "pipe:1"],
                                input=samples.astype(np.float32).tobytes(), capture_output=True, check=True)
        samples = np.frombuffer(result.stdout, dtype=np.float32).copy()
    if not SAMPLE_RATE <= len(samples) <= seconds * SAMPLE_RATE:
        raise ValueError("Speech does not fit its video cue.")
    rms = float(np.sqrt(np.mean(samples ** 2)))
    peak = float(np.max(abs(samples)))
    if not np.isfinite(samples).all() or rms < .001:
        raise ValueError("Speech contains invalid samples or no audible signal.")
    return samples * min(.14 / rms, .85 / peak)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample-only", action="store_true", help="Render only the first cue to audition the voice.")
    args = parser.parse_args()
    write_cues()
    sys.path.insert(0, str(VOICE / "py"))
    import onnxruntime as ort

    config = json.loads((VOICE / "tts_config.json").read_text(encoding="utf-8-sig"))
    assert config["sample_rate"] == SAMPLE_RATE
    provider = ["CPUExecutionProvider"]
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    sessions = [ort.InferenceSession(str(VOICE / f"{name}.onnx"), sess_options=options, providers=provider)
                for name in ("text_encoder", "duration_predictor", "flow", "decoder")]
    cues = CUES[:1] if args.sample_only else CUES
    phrases = [voiced_sentences(cue[3]) for cue in cues]
    tokens = iter(phonemes([sentence for parts in phrases for sentence in parts], config))
    random = np.random.default_rng(42)
    binary = ffmpeg_binary()
    target = BUILD / "narration"
    target.mkdir(exist_ok=True)
    for i, ((start, end, _, _), sentences) in enumerate(zip(cues, phrases, strict=True)):
        fragments = [trim(infer(next(tokens), sessions, config["speakers"]["SM"], random)) for _ in sentences]
        utterance = np.concatenate([part for n, audio in enumerate(fragments)
                                   for part in ((np.zeros(4500, dtype=np.float32), audio) if n else (audio,))])
        utterance = fit(utterance, end - start, binary)
        with wave.open(str(target / f"{i:02}.wav"), "wb") as out:
            out.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
            out.writeframes((utterance * 32767).astype("<i2").tobytes())
        print(f"SM · đoạn {i+1}/{len(cues)} · {len(utterance)/SAMPLE_RATE:.2f} giây", flush=True)


if __name__ == "__main__":
    main()
