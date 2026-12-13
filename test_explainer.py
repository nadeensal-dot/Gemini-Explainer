import json
import runpy
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import google.generativeai as genai


def test_system(tmp_path, monkeypatch):
    project_dir = Path(__file__).resolve().parent

    presentation = "AsyncIO Lecture.pptx"

    shutil.copy(project_dir / presentation, tmp_path / presentation)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    model = SimpleNamespace(
        generate_content_async=AsyncMock(
            return_value=SimpleNamespace(
                text="Test explanation"
            )
        )
    )

    monkeypatch.setattr(genai, "configure", lambda **kwargs: None)
    monkeypatch.setattr(genai, "GenerativeModel", lambda name: model)

    monkeypatch.setattr(
        sys, "argv", ["explainer.py", presentation]
    )

    output_path = Path(presentation).with_suffix(".json")

    assert not output_path.exists()

    runpy.run_path(
        str(project_dir / "explainer.py"),
        run_name="__main__"
    )

    assert output_path.exists()

    with open(output_path, encoding="utf-8") as file:
        results = json.load(file)

    assert len(results) == 18

    for result in results:
        assert result["slide_number"] > 0
        assert result["text"]
        assert result["explanation"]

    assert model.generate_content_async.await_count == 18
