from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import os
import uuid
import shutil
import subprocess

from faster_whisper import WhisperModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
TRANSCRIPT_DIR = "transcripts"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(TRANSCRIPT_DIR, exist_ok=True)

model = WhisperModel(
    "small",
    device="cuda",
    compute_type="float16"  
)

VIDEO_EXTENSIONS = {
    ".mp4",
    ".mkv",
    ".avi",
    ".mov",
    ".webm"
}


class YoutubeRequest(BaseModel):
    url: str


def save_txt(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def extract_audio(video_path, wav_path):

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            video_path,
            "-vn",
            "-ar",
            "16000",
            "-ac",
            "1",
            wav_path
        ],
        check=True
    )


def transcribe_file(path):

    segments, info = model.transcribe(
        path,
        beam_size=5
    )

    text = ""

    for segment in segments:
        text += segment.text

    return text.strip()


@app.get("/")
def health():
    return {
        "status": "ok",
        "service": "whisper-transcriber"
    }


@app.post("/transcribe")
async def transcribe(
    file: UploadFile = File(...)
):

    uid = str(uuid.uuid4())

    extension = os.path.splitext(
        file.filename
    )[1].lower()

    original_path = os.path.join(
        UPLOAD_DIR,
        uid + extension
    )

    with open(original_path, "wb") as buffer:
        shutil.copyfileobj(
            file.file,
            buffer
        )

    transcription_source = original_path

    if extension in VIDEO_EXTENSIONS:

        wav_path = os.path.join(
            UPLOAD_DIR,
            uid + ".wav"
        )

        extract_audio(
            original_path,
            wav_path
        )

        transcription_source = wav_path

    text = transcribe_file(
        transcription_source
    )

    txt_file = os.path.join(
        TRANSCRIPT_DIR,
        uid + ".txt"
    )

    save_txt(
        txt_file,
        text
    )

    return {
        "text": text,
        "txt_file": txt_file
    }


@app.post("/youtube")
async def youtube_transcribe(
    request: YoutubeRequest
):

    uid = str(uuid.uuid4())

    output_template = os.path.join(
        UPLOAD_DIR,
        uid
    )

    subprocess.run(
        [
            "yt-dlp",
            "-x",
            "--audio-format",
            "mp3",
            "-o",
            output_template,
            request.url
        ],
        check=True
    )

    mp3_file = output_template + ".mp3"

    text = transcribe_file(
        mp3_file
    )

    txt_file = os.path.join(
        TRANSCRIPT_DIR,
        uid + ".txt"
    )

    save_txt(
        txt_file,
        text
    )

    return {
        "text": text,
        "txt_file": txt_file
    }