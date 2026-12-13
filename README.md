# Gemini Explainer - Stage 0
#Nadeen Salah 214002677 nadeensal
## Description

A Python application that extracts text from PowerPoint
presentations and generates explanations using Google Gemini AI.

## Features

- PowerPoint text extraction
- Empty slide filtering
- Whitespace cleaning
- Asynchronous execution using asyncio
- Concurrent API requests
- JSON output
- Request timeout
- Error handling and logging
- Retry mechanism for API errors
- Reuse of previously successful explanations
- Command-line interface using argparse
- Automated testing using pytest

## Requirements

- Python 3.12
- python-pptx
- google-generativeai
- pytest
- Gemini API Key

## Installation

    python -m pip install -r requirements.txt

## API Key Setup (Windows PowerShell)

    $env:GEMINI_API_KEY = Read-Host "Enter Gemini API Key"

Never hardcode or commit your API key.

## Usage

    python explainer.py "AsyncIO Lecture.pptx"

To display available command-line arguments:

    python explainer.py --help

## Output

The application creates a JSON file with the same base
name as the PowerPoint presentation.

Each result contains:

- slide_number
- text
- explanation
- error (if processing fails)

## Testing

    python -m pytest -v

The system test uses mocked Gemini responses to verify
the application without consuming API quota.

## Gemini Model

gemini-3.5-flash-lite

The legacy google-generativeai SDK is used according
to the assignment instructions.
