import os
import time
import sys
import subprocess
import logging
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

UPLOADS_DIR = BASE_DIR / "uploads"
OUTPUTS_DIR = BASE_DIR / "outputs"
ENGINE_PATH = BASE_DIR / "explainer" / "engine.py"

UPLOADS_DIR.mkdir(exist_ok=True)
OUTPUTS_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s: %(message)s"
)


def process_files():
    for upload_path in UPLOADS_DIR.iterdir():
        if not upload_path.is_file():
            continue

        if upload_path.suffix.lower() != ".pptx":
            continue

        output_path = OUTPUTS_DIR / f"{upload_path.stem}.json"

        if output_path.exists():
            continue

        logging.info(f"Processing: {upload_path.name}")

        try:
            subprocess.run(
                [
                    sys.executable,
                    str(ENGINE_PATH),
                    str(upload_path)
                ],
                check=True
            )

            generated_json = upload_path.with_suffix(".json")
            generated_json.replace(output_path)

            logging.info(f"Finished: {upload_path.name}")

        except (OSError, subprocess.CalledProcessError) as error:
            logging.error(f"Processing failed: {error}")


def main():
    if not os.getenv("GEMINI_API_KEY", "").strip():
        raise SystemExit("Error: GEMINI_API_KEY is not set.")

    logging.info("Explainer worker started")

    while True:
        process_files()
        time.sleep(10)


if __name__ == "__main__":
    main()
