# SS4 Studios Music AI

Created by **SS4 Studios** and **Saksham**, Creator & Founder.

An experimental local web service for AI-assisted music workflows and visual
projects. This portfolio copy contains source code only. Generated tracks,
stems, uploaded audio, and rendered videos were intentionally left out pending
ownership and privacy review.

## Requirements

- Python 3.10 or newer
- Packages listed in `requirements.txt`
- A Hugging Face token (`HF_TOKEN`) for provider operations that require one

## Run locally

From this directory, create and activate a virtual environment, then install
dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:HF_TOKEN = "YOUR_HF_TOKEN_HERE"
python app.py
```

The application starts a local FastAPI service. Check the console for its
address. Keep tokens in environment variables; never commit them.

## Portfolio status

This source snapshot is not a hosted music service. Provider availability,
privacy behavior, and licensing for any future audio or video releases must be
reviewed before public deployment.
