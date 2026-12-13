import argparse
import os
import asyncio
import json
import logging
from pathlib import Path

import google.generativeai as genai
from google.api_core.exceptions import TooManyRequests, ServiceUnavailable
from pptx import Presentation


logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s"
)


def extract_slides(file_path):
    presentation = Presentation(file_path)
    slides = []

    for slide_number, slide in enumerate(presentation.slides, start=1):
        texts = []

        for shape in slide.shapes:
            if shape.has_text_frame:
                text = " ".join(shape.text.split())

                if text:
                    texts.append(text)

        if texts:
            slides.append({
                "slide_number": slide_number,
                "text": "\n".join(texts)
            })

    return slides


async def explain_slide(model, slide, semaphore):
    prompt = f"""
    Explain the following PowerPoint slide
    to a beginner software developer.
    Use simple words and examples when needed.

    Slide content:
    {slide["text"]}
    """

    last_error = ""

    for attempt in range(3):
        try:
            async with semaphore:
                response = await asyncio.wait_for(
                    model.generate_content_async(
                        prompt,
                        request_options={"retry": None}
                    ),
                    timeout=60
                )

            explanation = response.text

            logging.info(
                f'Slide {slide["slide_number"]} explained successfully'
            )

            return {
                **slide,
                "explanation": explanation
            }

        except (TooManyRequests, ServiceUnavailable) as error:
            last_error = str(error)

            if attempt == 2:
                break

            logging.warning(
                f"Slide {slide['slide_number']}: Retrying..."
            )

            await asyncio.sleep(30 * (2 ** attempt))

        except asyncio.TimeoutError:
            last_error = "Request timed out"
            break

        except Exception as error:
            last_error = str(error)
            break

    logging.error(
        f'Slide {slide["slide_number"]}: {last_error}'
    )

    return {
        **slide,
        "explanation": None,
        "error": last_error
    }


def load_previous_results(file_path):
    output_path = Path(file_path).with_suffix(".json")

    if not output_path.exists():
        return {}

    try:
        with open(output_path, "r", encoding="utf-8") as file:
            results = json.load(file)

        if not isinstance(results, list):
            raise ValueError("Invalid JSON structure")

        return {
            result["slide_number"]: result
            for result in results
            if isinstance(result, dict)
            and type(result.get("slide_number")) is int
            and result["slide_number"] > 0
            and isinstance(result.get("text"), str)
            and isinstance(result.get("explanation"), str)
            and result["explanation"].strip()
        }

    except (ValueError, UnicodeError) as error:
        logging.warning(
            f"Invalid JSON file: {error}. Starting again."
        )
        return {}


def save_explanations(file_path, results):
    output_path = Path(file_path).with_suffix(".json")

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, ensure_ascii=False)

    print(f"Explanations saved to: {output_path}")


async def main(file_path):
    slides = extract_slides(file_path)
    previous_results = load_previous_results(file_path)

    results = []
    pending_slides = []

    for slide in slides:
        number = slide["slide_number"]
        previous = previous_results.get(number)

        if previous and previous["text"] == slide["text"]:
            results.append(previous)
            logging.info(f"Slide {number}: Already explained")
        else:
            pending_slides.append(slide)

    if pending_slides:
        api_key = os.getenv("GEMINI_API_KEY", "").strip()

        if not api_key:
            raise SystemExit(
                "Error: GEMINI_API_KEY is not set. "
                "Please configure your API key."
            )

        genai.configure(api_key=api_key)

        model = genai.GenerativeModel("gemini-3.5-flash-lite")

        semaphore = asyncio.Semaphore(2)

        tasks = [
            explain_slide(model, slide, semaphore)
            for slide in pending_slides
        ]

        new_results = await asyncio.gather(*tasks)
        results.extend(new_results)

    results.sort(key=lambda slide: slide["slide_number"])

    save_explanations(file_path, results)

    successful = sum(
        bool(slide.get("explanation"))
        for slide in results
    )

    print(f"Total slides: {len(results)}")
    print(f"Successful: {successful}")
    print(f"Failed: {len(results) - successful}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Explain PowerPoint slides using Gemini AI"
    )

    parser.add_argument(
        "file_path",
        help="Path to the PowerPoint file"
    )

    args = parser.parse_args()

    asyncio.run(main(args.file_path))
