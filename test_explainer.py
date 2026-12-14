
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from uuid import UUID

import pytest
import requests

from client.api_client import ExplainerClient


BASE_DIR = Path(__file__).resolve().parent


def test_system(tmp_path):
    presentation = "AsyncIO Lecture.pptx"

    files = [
        "web_api/app.py",
        "explainer/worker.py",
        "explainer/engine.py",
        presentation,
    ]

    # Copy the project components into a temporary folder.
    for filename in files:
        source = BASE_DIR / filename
        destination = tmp_path / filename
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)

    # Replace the engine with a test version that mocks Gemini.
    engine = tmp_path / "explainer" / "engine.py"
    real_engine = tmp_path / "explainer" / "real_engine.py"
    engine.rename(real_engine)

    engine.write_text(
        'import runpy\n'
        'from pathlib import Path\n'
        'from types import SimpleNamespace\n'
        'from unittest.mock import AsyncMock\n'
        'import google.generativeai as genai\n'
        'genai.configure = lambda **kwargs: None\n'
        'genai.GenerativeModel = lambda name: SimpleNamespace(\n'
        '    generate_content_async=AsyncMock(\n'
        '        return_value=SimpleNamespace(text="Test explanation")\n'
        '    )\n'
        ')\n'
        'runpy.run_path(\n'
        '    str(Path(__file__).with_name("real_engine.py")),\n'
        '    run_name="__main__"\n'
        ')\n',
        encoding="utf-8",
    )

    # Find an available port for the Web API.
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    base_url = f"http://127.0.0.1:{port}"

    env = os.environ.copy()
    env["GEMINI_API_KEY"] = "test-key"

    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "flask",
            "--app",
            "web_api.app",
            "run",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--no-reload",
        ],
        cwd=tmp_path,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    worker = None

    try:
        client = ExplainerClient(base_url=base_url)

        # Wait for the Web API to start.
        for _ in range(50):
            if server.poll() is not None:
                pytest.fail("Web API stopped unexpectedly")

            try:
                response = requests.get(base_url, timeout=1)
                if response.status_code == 200:
                    break
            except requests.RequestException:
                pass

            time.sleep(0.2)
        else:
            pytest.fail("Web API did not start")

        # Upload the presentation using the Python Client.
        uid = client.upload(str(tmp_path / presentation))

        assert str(UUID(uid)) == uid

        # Check that the file is initially pending.
        result = client.status(uid)

        assert result.status == "pending"
        assert not result.is_done()
        assert result.explanation is None

        # Start the independent Worker.
        worker = subprocess.Popen(
            [sys.executable, "explainer/worker.py"],
            cwd=tmp_path,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        # Wait until the Worker processes the presentation.
        for _ in range(60):
            if worker.poll() is not None:
                pytest.fail("Worker stopped unexpectedly")

            result = client.status(uid)

            if result.is_done():
                break

            time.sleep(1)

        # Verify the final result through the Python Client.
        assert result.is_done()
        assert result.status == "done"
        assert result.filename == presentation
        assert len(result.explanation) == 18

        assert all(
            slide["explanation"]
            for slide in result.explanation
        )

        # Verify that the output JSON was saved.
        outputs = list((tmp_path / "outputs").glob("*.json"))

        assert len(outputs) == 1
        assert outputs[0].exists()

    finally:
        if worker is not None and worker.poll() is None:
            worker.terminate()
            worker.wait(timeout=10)

        if server.poll() is None:
            server.terminate()
            server.wait(timeout=10)
