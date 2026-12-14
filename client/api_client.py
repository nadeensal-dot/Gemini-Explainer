import requests
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional


@dataclass
class Status:
    status: str
    filename: str
    timestamp: datetime
    explanation: Optional[list]

    def is_done(self) -> bool:
        return self.status == "done"


class ExplainerClient:

    def __init__(self, base_url="http://127.0.0.1:5000"):
        self.base_url = base_url.rstrip("/")

    def upload(self, file_path: str) -> str:
        path = Path(file_path)

        with open(path, "rb") as file:
            response = requests.post(
                f"{self.base_url}/upload",
                files={"file": (path.name, file)},
                timeout=60
            )

        response.raise_for_status()

        return response.json()["uid"]

    def status(self, uid: str) -> Status:
        response = requests.get(
            f"{self.base_url}/status",
            params={"uid": uid},
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        return Status(
            status=data["status"],
            filename=data["filename"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            explanation=data["explanation"]
        )
