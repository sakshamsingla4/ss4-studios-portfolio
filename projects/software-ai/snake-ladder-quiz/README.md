# Snake-Ladder Quiz

Created by **SS4 Studios** and **Saksham**, Creator & Founder.

A small browser-based quiz game experiment with an Eel/Python desktop wrapper.
The duplicate copy on Pendrive 2 had matching source hashes; this curated copy
uses one source version.

## Requirements

- Python 3.10 or newer
- Google Chrome
- Packages listed in `requirements.txt`

## Run locally

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python backend.py
```

The game opens through Eel. AI-generated questions depend on the optional
provider in `g4f`; the app includes fallback questions if that provider is
unavailable.

## Portfolio status

This is a prototype source snapshot. It has not been independently tested on
other machines, and the portfolio copy excludes generated outputs and user
data.
