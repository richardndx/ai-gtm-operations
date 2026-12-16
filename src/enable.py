"""Interactive opt-in for a single local session. Does not persist the key."""

import getpass
import os

import uvicorn

from .api import app, init

if __name__ == "__main__":
    print(
        "Gemini receives selected public text. Quotas and billing depend on your Google project."
    )
    if input("Type ENABLE to allow provider calls for this session: ") != "ENABLE":
        raise SystemExit()
    key = getpass.getpass("Gemini API key (hidden): ").strip()
    if not key:
        raise SystemExit("No key entered")
    os.environ["GEMINI_API_KEY"] = key
    os.environ["ENABLE_GEMINI"] = "yes"
    init()
    uvicorn.run(app, host="127.0.0.1", port=8765)
