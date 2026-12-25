# Bangla Speech-to-Text

Turns spoken Bangla into text and subtitles on an ordinary laptop. No GPU and no API key, and the audio never leaves the computer.

![Web page showing a Bangla transcript](docs/screenshot.png)

**Live demo:** https://bangla-speech-to-text-yusuf.vercel.app (downloads a 290 MB model once; audio is never uploaded)

## The problem

The standard Whisper `small` model does badly on Bangla. On the first test clip it wrote Hindi letters:

| | Text |
|---|---|
| Spoken | আজ ঢাকায় অনেক বৃষ্টি হচ্ছে, তাই রাস্তায় যানজট বেশি। |
| Standard Whisper small | आज दखाय अनिक भीष्टी हुच्टे ताई रास्ताई जानज़ भीषी |
| This project | আজ ঢাকায় অনেক বিষ্টি হচ্ছে তাই রাস্তায় জানজের বেশি। |

This project uses Whisper models fine-tuned on Bangla instead.

## Run it

Needs Python 3.10 or newer and about 500 MB for the model.

```bash
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python download_model.py          # once; works offline after this

python app.py                     # web page at http://127.0.0.1:8002
python app.py talk.mp3            # print the text
python app.py talk.mp3 --srt talk.srt
```

The web page records from the microphone or takes an audio or video file, up to 25 MB and 30 minutes.

## Results

`python evaluate.py` on the four clips in `samples/`:

| Measure | Result |
|---|---|
| Word error rate | 18.4% (7 of 38 words) |
| Character error rate | 5.5% |
| Speed, i5-10310U with little free RAM | 17.4 s of audio in 68.5 s |

Most errors are one wrong letter, such as দাল for ডাল. **These clips are clean synthetic speech** made with `make_samples.py`, and there are only four. Real voices, noise and regional accents will give more errors.

## Two models

| Option | Size | Notes |
|---|---|---|
| `fast` (default) | 484 MB | Good on a laptop with 8 GB of RAM |
| `accurate` | 775 MB | Larger and much slower. It got every word right on the one clip tried here. Its subtitles are coarse, up to 30 s each |

For the second one, run `python download_model.py accurate`, then add `--model accurate`.

## Limits

- Slower than real time on this laptop, so it does not transcribe live.
- It does not tell speakers apart.
- Check names and numbers by hand.

## Privacy

The server listens only on `127.0.0.1`, refuses requests from other websites, and does not save or log audio or text.

## Web demo

`site/` runs a Bangla Whisper model inside the visitor's browser with Transformers.js. It is a different model from the Python app, takes up to 5 minutes of audio and makes no subtitles. On the same four clips it got 8 of 38 words wrong (21.1%) and took 23-28 s per clip on this laptop.

Publish it with `vercel deploy --prod`. After changing the page text, run `python build_text.py site`.

## Tests

```bash
python -m unittest
```

The tests use a fake model and finish in seconds. `evaluate.py` checks the real one.

## Credits

- `fast`: [livli/whisper-small-bn-ct2](https://huggingface.co/livli/whisper-small-bn-ct2), from [anuragshas/whisper-small-bn](https://huggingface.co/anuragshas/whisper-small-bn), Apache-2.0
- `accurate`: [SayedShaun/bengali-whisper-medium-ct2](https://huggingface.co/SayedShaun/bengali-whisper-medium-ct2), weights by tugstugi (team Chimege), Apache-2.0
- Web demo: [shamim1122/whisper-small-bangla-onnx](https://huggingface.co/shamim1122/whisper-small-bangla-onnx), from [arif11/bangla-ASR-v5](https://huggingface.co/arif11/bangla-ASR-v5), Apache-2.0
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper), MIT

The code is under the MIT License.
