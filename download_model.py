"""Download a free Bangla model: python download_model.py [fast|accurate]"""

import argparse

from huggingface_hub import hf_hub_download, snapshot_download

from stt.engine import DEFAULT_MODEL, MODELS


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS, nargs="?", default=DEFAULT_MODEL)
    info = MODELS[parser.parse_args().model]
    snapshot_download(info.repo, revision=info.revision, local_dir=info.folder)
    if not (info.folder / "tokenizer.json").exists():
        # Without this file faster-whisper would go online on every start.
        hf_hub_download("openai/whisper-tiny", "tokenizer.json", local_dir=info.folder)
    print(f"Ready: {info.folder}")


if __name__ == "__main__":
    main()
