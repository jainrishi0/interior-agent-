"""Start the local web app: python run.py  (http://127.0.0.1:8000)"""
import os

import uvicorn

if __name__ == "__main__":
    uvicorn.run("ii.api:app", host=os.environ.get("II_HOST", "127.0.0.1"), port=int(os.environ.get("II_PORT", "8000")))
