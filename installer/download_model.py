from pathlib import Path
from huggingface_hub import snapshot_download
import argparse

MODEL_ID = "Nimruz/Nava-ct2"
MODEL_REVISION = "f13b8604be2e0776b5015a4b8ccb3b6ea1dfa99c"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--destination",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "models" / "Nava-ct2",
    )
    args = parser.parse_args()

    destination = args.destination.resolve()

    print("Downloading Nava speech recognition model...", flush=True)

    snapshot_download(
        repo_id=MODEL_ID,
        revision=MODEL_REVISION,
        local_dir=destination,
        token=False,
    )

    print(f"Model ready: {destination}", flush=True)


if __name__ == "__main__":
    main()
