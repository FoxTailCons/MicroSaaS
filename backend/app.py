import json
import logging
import math
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from threading import Lock, Timer
from typing import Any, Literal
from urllib.error import URLError
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit
from urllib.request import Request as UrlRequest
from urllib.request import urlopen

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse, Response, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from pymongo import MongoClient, ReturnDocument
from pymongo.collection import Collection
from pymongo.errors import DuplicateKeyError, PyMongoError

logger = logging.getLogger("baixador")
DRIVE_DOWNLOAD_HOSTS = {"drive.google.com", "drive.usercontent.google.com"}
INSTALLER_DOWNLOAD_TIMEOUT_SECONDS = 30
MAX_DRIVE_CONFIRMATION_HTML_BYTES = 1024 * 1024

MAX_URL_LENGTH = 2048
MAX_DURATION_SECONDS = 2 * 60 * 60
MAX_FILE_SIZE_BYTES = 200 * 1024 * 1024
MAX_VIDEO_DURATION_SECONDS = 2 * 60 * 60
MAX_REQUESTS_PER_IP = 3
RATE_WINDOW_SECONDS = 15 * 60
FILE_RETENTION_SECONDS = 30 * 60
MAX_DOWNLOAD_SECONDS = 30 * 60
MAX_VIDEO_CONVERSION_SECONDS = MAX_DOWNLOAD_SECONDS
MAX_PLAYLIST_PROCESSING_SECONDS = 6 * 60 * 60
MAX_PLAYLIST_ITEMS = 120
MAX_PLAYLIST_TOTAL_DURATION_SECONDS = 10 * 60 * 60
SHORT_SLUG_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,25}$")
SHORT_URL_MAX_LENGTH = 2048
SHORTEN_REQUESTS_PER_IP = 20
SHORTEN_RATE_WINDOW_SECONDS = 60

MONGODB_URI = os.environ.get("MONGODB_URI", "").strip()
MONGODB_DATABASE = os.environ.get("MONGODB_DATABASE", "baixador_mp3")
APP_FILE = Path(__file__).resolve()


def _default_desktop_installer_root(app_file: Path) -> Path:
    if len(app_file.parents) > 2:
        return app_file.parents[2] / "Baixador de MP3-windows-desktop-installer"
    return app_file.parent / "installers"


DESKTOP_INSTALLER_ROOT = Path(
    os.environ.get(
        "DESKTOP_INSTALLER_ROOT",
        str(_default_desktop_installer_root(APP_FILE)),
    )
)
WINDOWS_INSTALLER_PATH = Path(
    os.environ.get(
        "WINDOWS_INSTALLER_PATH",
        str(DESKTOP_INSTALLER_ROOT / "dist" / "BaixadorMP3-Setup.exe"),
    )
)
ANDROID_INSTALLER_PATH = Path(
    os.environ.get(
        "ANDROID_INSTALLER_PATH",
        str(
            DESKTOP_INSTALLER_ROOT
            / "android"
            / "app"
            / "build"
            / "outputs"
            / "apk"
            / "debug"
            / "app-debug.apk"
        ),
    )
)

# Instaladores grandes (89-104 MB) sao servidos direto do GitHub (Git LFS):
# o servico free do Render dorme e tem banda limitada para esse tamanho.
DEFAULT_WINDOWS_INSTALLER_URL = (
    "https://media.githubusercontent.com/media/FoxTailCons/MicroSaaS/main/backend/installers/BaixadorMP3-Setup.exe"
)
DEFAULT_ANDROID_INSTALLER_URL = (
    "https://media.githubusercontent.com/media/FoxTailCons/MicroSaaS/main/backend/installers/BaixadorMP3.apk"
)

YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
}

DOWNLOAD_ROOT = Path(
    os.environ.get(
        "DOWNLOAD_ROOT",
        str(Path(tempfile.gettempdir()) / "baixador-mp3"),
    )
)


def parse_supported_youtube_url(value: str):
    if (
        not value
        or len(value) > MAX_URL_LENGTH
        or value != value.strip()
        or any(character.isspace() or ord(character) < 32 for character in value)
    ):
        return False

    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        return None

    hostname = parsed.hostname
    if (
        parsed.scheme != "https"
        or hostname not in YOUTUBE_HOSTS
        or parsed.username is not None
        or parsed.password is not None
        or port not in (None, 443)
    ):
        return None

    return parsed


def is_supported_youtube_url(value: str) -> bool:
    parsed = parse_supported_youtube_url(value)
    if parsed is None:
        return False

    segments = [segment for segment in parsed.path.split("/") if segment]
    if parsed.hostname == "youtu.be":
        return len(segments) == 1

    if parsed.path == "/watch":
        return bool(parse_qs(parsed.query).get("v", [""])[0])

    return len(segments) == 2 and segments[0] in {"shorts", "live", "embed"}


def is_supported_youtube_playlist_url(value: str) -> bool:
    parsed = parse_supported_youtube_url(value)
    return (
        parsed is not None
        and parsed.path == "/playlist"
        and bool(parse_qs(parsed.query).get("list", [""])[0])
    )


JobStatus = Literal["queued", "downloading", "processing", "completed", "failed"]


@dataclass
class PlaylistItem:
    index: int
    title: str
    video_id: str | None
    duration: float | None
    status: JobStatus = "queued"
    message: str = "Aguardando."
    progress: float | None = None
    file_name: str | None = None


@dataclass
class DownloadJob:
    id: str
    directory: Path
    status: JobStatus
    message: str
    created_at: float
    updated_at: float
    kind: Literal["video", "playlist", "conversion"] = "video"
    output_format: str | None = None
    progress: float | None = None
    finished_at: float | None = None
    items: list[PlaylistItem] = field(default_factory=list)


class JobStore:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self._jobs: dict[str, DownloadJob] = {}
        self._requests: dict[str, deque[float]] = defaultdict(deque)
        self._active_job_id: str | None = None
        self._lock = Lock()

    def _remove_expired_locked(self, now: float) -> None:
        for job_id, job in list(self._jobs.items()):
            if job.finished_at is None or now - job.finished_at < FILE_RETENTION_SECONDS:
                continue
            if job.directory.parent.resolve() != self.root:
                logger.error("Refusing to remove a job outside the temporary directory")
                continue
            try:
                shutil.rmtree(job.directory)
            except FileNotFoundError:
                pass
            except OSError:
                logger.warning("Could not remove an expired temporary download")
                continue
            del self._jobs[job_id]

        for client, requests in list(self._requests.items()):
            while requests and now - requests[0] >= RATE_WINDOW_SECONDS:
                requests.popleft()
            if not requests:
                del self._requests[client]

    @staticmethod
    def _copy(job: DownloadJob) -> DownloadJob:
        return replace(job, items=[replace(item) for item in job.items])

    def create(
        self,
        client: str,
        *,
        kind: Literal["video", "playlist", "conversion"] = "video",
        output_format: str | None = None,
    ) -> DownloadJob:
        now = time.monotonic()
        with self._lock:
            self._remove_expired_locked(now)
            if self._active_job_id is not None:
                raise HTTPException(
                    status_code=429,
                    detail="Já existe uma conversão em andamento. Tente novamente depois.",
                )

            requests = self._requests[client]
            if len(requests) >= MAX_REQUESTS_PER_IP:
                raise HTTPException(
                    status_code=429,
                    detail="Limite temporário atingido. Aguarde alguns minutos e tente novamente.",
                )

            job_id = os.urandom(24).hex()
            directory = self.root / job_id
            directory.mkdir()
            job = DownloadJob(
                id=job_id,
                directory=directory,
                status="queued",
                message="Preparando o download.",
                created_at=now,
                updated_at=now,
                kind=kind,
                output_format=output_format,
            )
            self._jobs[job_id] = job
            requests.append(now)
            self._active_job_id = job_id
            return self._copy(job)

    def get(self, job_id: str) -> DownloadJob | None:
        with self._lock:
            self._remove_expired_locked(time.monotonic())
            job = self._jobs.get(job_id)
            return self._copy(job) if job is not None else None

    def discard(self, job_id: str) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            try:
                shutil.rmtree(job.directory)
            except FileNotFoundError:
                pass
            except OSError:
                logger.warning("Could not remove a rejected video upload")
                job.status = "failed"
                job.finished_at = time.monotonic()
                if self._active_job_id == job_id:
                    self._active_job_id = None
                return
            del self._jobs[job_id]
            if self._active_job_id == job_id:
                self._active_job_id = None

    def set_playlist_items(self, job_id: str, items: list[PlaylistItem]) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            job.items = [replace(item) for item in items]
            job.status = "downloading"
            job.message = f"Playlist carregada. {len(items)} faixas na fila."
            job.progress = 0
            job.updated_at = time.monotonic()

    def update_playlist_item(
        self,
        job_id: str,
        item_index: int,
        *,
        status: JobStatus,
        message: str,
        progress: float | None = None,
        file_name: str | None = None,
    ) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None or not 1 <= item_index <= len(job.items):
                return
            item = job.items[item_index - 1]
            item.status = status
            item.message = message
            item.progress = progress
            if file_name is not None:
                item.file_name = file_name
            if status in {"queued", "downloading"}:
                job.status = "downloading"
            elif status == "processing":
                job.status = "processing"
            completed = sum(
                100 if entry.status in {"completed", "failed"} else entry.progress or 0
                for entry in job.items
            )
            job.progress = completed / len(job.items) if job.items else 0
            job.message = f"Faixa {item_index} de {len(job.items)}: {message}"
            job.updated_at = time.monotonic()

    def update(
        self,
        job_id: str,
        *,
        status: JobStatus,
        message: str,
        progress: float | None = None,
    ) -> None:
        now = time.monotonic()
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            job.status = status
            job.message = message
            job.progress = progress
            job.updated_at = now
            if status in {"completed", "failed"}:
                job.finished_at = now
                if self._active_job_id == job_id:
                    self._active_job_id = None

    def remove_expired(self) -> None:
        with self._lock:
            self._remove_expired_locked(time.monotonic())


store = JobStore(DOWNLOAD_ROOT)
shorten_requests: dict[str, deque[float]] = defaultdict(deque)
shorten_requests_lock = Lock()
mongo_client: MongoClient | None = None
mongo_collection: Collection[dict[str, Any]] | None = None
mongo_lock = Lock()


def schedule_job_expiration() -> None:
    timer = Timer(FILE_RETENTION_SECONDS, store.remove_expired)
    timer.daemon = True
    timer.start()


allowed_origins = [
    origin.strip()
    for origin in os.environ.get("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]
if not allowed_origins:
    raise RuntimeError("ALLOWED_ORIGINS must contain at least one origin")

app = FastAPI(
    title="Baixador de MP3",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class DownloadRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: str = Field(min_length=12, max_length=MAX_URL_LENGTH)


def get_links_collection() -> Collection[dict[str, Any]]:
    global mongo_client, mongo_collection
    if not MONGODB_URI:
        raise HTTPException(
            status_code=503,
            detail="O serviço de links não está configurado. Defina MONGODB_URI.",
        )

    with mongo_lock:
        if mongo_collection is not None:
            return mongo_collection
        if mongo_client is None:
            mongo_client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000)
        client = mongo_client

    try:
        client.admin.command("ping")
        collection = client[MONGODB_DATABASE]["short_links"]
        collection.create_index("slug", unique=True)
        with mongo_lock:
            mongo_collection = collection
        return collection
    except PyMongoError as error:
        logger.exception("Could not connect to the short-link database")
        raise HTTPException(
            status_code=503,
            detail="O banco de dados do encurtador está indisponível.",
        ) from error


def is_valid_short_url(value: str) -> bool:
    if (
        not value
        or len(value) > SHORT_URL_MAX_LENGTH
        or value != value.strip()
        or "\\" in value
        or any(character.isspace() or ord(character) < 32 for character in value)
    ):
        return False
    try:
        parsed = urlsplit(value)
        _ = parsed.port
        return (
            parsed.scheme in {"http", "https"}
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
        )
    except ValueError:
        return False


def check_shorten_rate_limit(client: str) -> None:
    now = time.monotonic()
    with shorten_requests_lock:
        requests = shorten_requests[client]
        while requests and now - requests[0] >= SHORTEN_RATE_WINDOW_SECONDS:
            requests.popleft()
        if len(requests) >= SHORTEN_REQUESTS_PER_IP:
            raise HTTPException(
                status_code=429,
                detail="Limite de solicitações excedido. Aguarde e tente novamente.",
            )
        requests.append(now)


def get_link_or_404(slug: str) -> dict[str, Any]:
    if not SHORT_SLUG_PATTERN.fullmatch(slug):
        raise HTTPException(status_code=404, detail="Link não encontrado.")
    try:
        link = get_links_collection().find_one({"slug": slug})
    except PyMongoError as error:
        logger.exception("Could not read a short link")
        raise HTTPException(
            status_code=503,
            detail="O banco de dados do encurtador está indisponível.",
        ) from error
    if link is None:
        raise HTTPException(status_code=404, detail="Link não encontrado.")
    return link


def get_job_or_404(job_id: str) -> DownloadJob:
    if not re.fullmatch(r"[a-f0-9]{48}", job_id):
        raise HTTPException(status_code=404, detail="Download não encontrado.")
    job = store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Download não encontrado ou expirado.")
    return job


class PlaylistError(Exception):
    pass


def download_audio(
    job_id: str,
    url: str,
    output_template: str,
    *,
    item_index: int | None = None,
    deadline: float | None = None,
) -> Path:
    job = store.get(job_id)
    if job is None:
        raise RuntimeError("Download job expired")

    import yt_dlp

    started_at = time.monotonic()

    def filter_video(info: dict, *, incomplete: bool) -> str | None:
        if info.get("is_live") or info.get("live_status") in {"is_live", "is_upcoming"}:
            return "Transmissões ao vivo não são aceitas."
        duration = info.get("duration")
        if duration is not None and duration > MAX_DURATION_SECONDS:
            return "O vídeo excede o limite de duração."
        return None

    def update_progress(event: dict) -> None:
        now = time.monotonic()
        if now - started_at > MAX_DOWNLOAD_SECONDS or (
            deadline is not None and now > deadline
        ):
            raise yt_dlp.utils.DownloadError("Tempo máximo de processamento excedido.")

        if event.get("status") == "finished":
            if item_index is None:
                store.update(
                    job_id,
                    status="processing",
                    message="Convertendo o áudio para MP3.",
                )
            else:
                store.update_playlist_item(
                    job_id,
                    item_index,
                    status="processing",
                    message="Convertendo para MP3.",
                )
            return

        downloaded = event.get("downloaded_bytes")
        total = event.get("total_bytes") or event.get("total_bytes_estimate")
        progress = None
        if downloaded is not None and total:
            progress = min(99.0, downloaded * 100 / total)
        if item_index is None:
            store.update(
                job_id,
                status="downloading",
                message="Baixando áudio do YouTube.",
                progress=progress,
            )
        else:
            store.update_playlist_item(
                job_id,
                item_index,
                status="downloading",
                message="Baixando áudio.",
                progress=progress,
            )

    if item_index is None:
        store.update(
            job_id,
            status="downloading",
            message="Baixando áudio do YouTube.",
        )
    else:
        store.update_playlist_item(
            job_id,
            item_index,
            status="downloading",
            message="Baixando áudio.",
        )

    options = {
        "format": "bestaudio/best",
        "outtmpl": output_template,
        "noplaylist": True,
        "max_downloads": 1,
        "max_filesize": MAX_FILE_SIZE_BYTES,
        "match_filter": filter_video,
        "socket_timeout": 15,
        "retries": 1,
        "fragment_retries": 1,
        "extractor_retries": 1,
        "concurrent_fragment_downloads": 1,
        "quiet": True,
        "no_warnings": True,
        "progress_hooks": [update_progress],
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
    }

    with yt_dlp.YoutubeDL(options) as downloader:
        result = downloader.download([url])

    if time.monotonic() - started_at > MAX_DOWNLOAD_SECONDS or (
        deadline is not None and time.monotonic() > deadline
    ):
        raise RuntimeError("Tempo máximo de processamento excedido.")

    audio_file = Path(output_template.replace("%(ext)s", "mp3"))
    if result != 0 or not audio_file.is_file():
        raise RuntimeError("The expected MP3 file was not created")
    return audio_file


def run_download(job_id: str, url: str) -> None:
    job = store.get(job_id)
    if job is None:
        return

    try:
        download_audio(job_id, url, str(job.directory / "audio.%(ext)s"))
        store.update(
            job_id,
            status="completed",
            message="MP3 pronto para baixar.",
            progress=100,
        )
    except Exception as error:
        logger.error("Download failed (%s)", type(error).__name__)
        store.update(
            job_id,
            status="failed",
            message="Não foi possível converter. Confira se o vídeo está público e dentro dos limites.",
        )
    schedule_job_expiration()


VIDEO_OUTPUT_FORMATS = {
    "gif": {
        "media_type": "image/gif",
        "filename": "convertido.gif",
        "arguments": [
            "-map", "0:v:0", "-vf", "fps=12,scale=640:-1:flags=lanczos",
            "-an", "-loop", "0", "-f", "gif",
        ],
    },
    "mp4": {
        "media_type": "video/mp4",
        "filename": "convertido.mp4",
        "arguments": [
            "-map", "0:v:0", "-map", "0:a?", "-c:v", "libx264",
            "-preset", "veryfast", "-crf", "23", "-c:a", "aac",
            "-b:a", "128k", "-movflags", "+faststart", "-f", "mp4",
        ],
    },
    "webm": {
        "media_type": "video/webm",
        "filename": "convertido.webm",
        "arguments": [
            "-map", "0:v:0", "-map", "0:a?", "-c:v", "libvpx-vp9",
            "-deadline", "realtime", "-cpu-used", "5", "-crf", "32",
            "-b:v", "0", "-c:a", "libopus", "-f", "webm",
        ],
    },
    "mp3": {
        "media_type": "audio/mpeg",
        "filename": "convertido.mp3",
        "arguments": ["-map", "0:a:0", "-vn", "-c:a", "libmp3lame", "-b:a", "192k", "-f", "mp3"],
    },
    "wav": {
        "media_type": "audio/wav",
        "filename": "convertido.wav",
        "arguments": ["-map", "0:a:0", "-vn", "-c:a", "pcm_s16le", "-f", "wav"],
    },
}


def convert_video(job_id: str, output_format: str) -> None:
    job = store.get(job_id)
    if job is None:
        return

    input_path = job.directory / "input-video"
    output_path = job.directory / f"converted.{output_format}"
    store.update(job_id, status="processing", message="Validando e convertendo o vídeo.")

    try:
        ffmpeg = shutil.which("ffmpeg")
        ffprobe = shutil.which("ffprobe")
        if ffmpeg is None or ffprobe is None:
            raise FileNotFoundError("FFmpeg/FFprobe não está instalado.")

        probe = subprocess.run(
            [
                ffprobe, "-v", "error", "-show_entries",
                "format=duration:stream=codec_type", "-of", "json", str(input_path),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        try:
            metadata = json.loads(probe.stdout)
        except json.JSONDecodeError as error:
            raise ValueError("Não foi possível ler o arquivo de vídeo.") from error
        streams = metadata.get("streams", [])
        if not any(stream.get("codec_type") == "video" for stream in streams):
            raise ValueError("O arquivo não contém uma faixa de vídeo.")
        if output_format in {"mp3", "wav"} and not any(
            stream.get("codec_type") == "audio" for stream in streams
        ):
            raise ValueError("O arquivo não contém uma faixa de áudio.")

        try:
            duration = float(metadata.get("format", {}).get("duration", 0))
        except (TypeError, ValueError) as error:
            raise ValueError("Não foi possível verificar a duração do vídeo.") from error
        if not math.isfinite(duration) or duration <= 0 or duration > MAX_VIDEO_DURATION_SECONDS:
            raise ValueError("A duração do vídeo é inválida ou ultrapassa 2 horas.")

        conversion = VIDEO_OUTPUT_FORMATS[output_format]
        subprocess.run(
            [
                ffmpeg, "-y", "-nostdin", "-v", "error", "-i", str(input_path),
                *conversion["arguments"], "-fs", str(MAX_FILE_SIZE_BYTES), str(output_path),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=MAX_VIDEO_CONVERSION_SECONDS,
        )
        if not output_path.is_file() or output_path.stat().st_size == 0:
            raise RuntimeError("O FFmpeg não criou um arquivo de saída.")
        if output_path.stat().st_size >= MAX_FILE_SIZE_BYTES:
            raise ValueError("O arquivo convertido ultrapassou o limite de 200 MB.")

        store.update(
            job_id,
            status="completed",
            message=f"Conversão para {output_format.upper()} concluída.",
            progress=100,
        )
    except FileNotFoundError:
        logger.error("Video conversion unavailable: FFmpeg/FFprobe is missing")
        store.update(
            job_id,
            status="failed",
            message="Conversão indisponível: FFmpeg não está instalado no servidor.",
        )
    except ValueError as error:
        store.update(job_id, status="failed", message=str(error))
    except subprocess.TimeoutExpired:
        logger.warning("Video conversion timed out for format %s", output_format)
        store.update(
            job_id,
            status="failed",
            message="A conversão excedeu o tempo máximo de 30 minutos.",
        )
    except Exception as error:
        logger.error("Video conversion failed (%s)", type(error).__name__)
        store.update(
            job_id,
            status="failed",
            message="Não foi possível converter o arquivo. Confira se ele está íntegro e tente novamente.",
        )
    finally:
        schedule_job_expiration()


def run_playlist(job_id: str, url: str) -> None:
    if store.get(job_id) is None:
        return

    try:
        import yt_dlp

        options = {
            "extract_flat": "in_playlist",
            "playlistend": MAX_PLAYLIST_ITEMS + 1,
            "quiet": True,
            "no_warnings": True,
            "socket_timeout": 15,
            "extractor_retries": 1,
        }
        with yt_dlp.YoutubeDL(options) as downloader:
            playlist = downloader.extract_info(url, download=False)

        entries = list(playlist.get("entries") or []) if playlist else []
        playlist_count = playlist.get("playlist_count") if playlist else None
        if len(entries) > MAX_PLAYLIST_ITEMS or (
            isinstance(playlist_count, int) and playlist_count > MAX_PLAYLIST_ITEMS
        ):
            raise PlaylistError(
                f"A playlist ultrapassa o limite de {MAX_PLAYLIST_ITEMS} faixas."
            )
        if not entries:
            raise PlaylistError("Não foram encontradas faixas públicas na playlist.")

        items = []
        total_duration = 0
        for index, entry in enumerate(entries, start=1):
            title = str(entry.get("title") or "Faixa indisponível")[:200] if entry else "Faixa indisponível"
            video_id = str(entry.get("id") or "") if entry else ""
            duration = entry.get("duration") if entry else None
            valid_video_id = re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id)
            valid_duration = isinstance(duration, (int, float)) and duration > 0
            if not valid_video_id or not valid_duration:
                items.append(
                    PlaylistItem(
                        index=index,
                        title=title,
                        video_id=None,
                        duration=None,
                        status="failed",
                        message="Vídeo indisponível ou sem duração verificável.",
                        progress=100,
                    )
                )
                continue
            if duration > MAX_DURATION_SECONDS:
                items.append(
                    PlaylistItem(
                        index=index,
                        title=title,
                        video_id=video_id,
                        duration=duration,
                        status="failed",
                        message="O vídeo excede o limite de duração.",
                        progress=100,
                    )
                )
                continue
            total_duration += duration
            items.append(
                PlaylistItem(
                    index=index,
                    title=title,
                    video_id=video_id,
                    duration=duration,
                )
            )

        if total_duration > MAX_PLAYLIST_TOTAL_DURATION_SECONDS:
            max_minutes = MAX_PLAYLIST_TOTAL_DURATION_SECONDS // 60
            raise PlaylistError(
                f"A duração total da playlist ultrapassa {max_minutes} minutos."
            )

        store.set_playlist_items(job_id, items)
        if not any(item.status == "queued" for item in items):
            store.update(
                job_id,
                status="failed",
                message="Nenhuma faixa da playlist está disponível para conversão.",
                progress=100,
            )
            schedule_job_expiration()
            return

        deadline = time.monotonic() + MAX_PLAYLIST_PROCESSING_SECONDS
        job = store.get(job_id)
        if job is None:
            return
        for item in job.items:
            if item.status != "queued":
                continue
            if time.monotonic() >= deadline:
                store.update_playlist_item(
                    job_id,
                    item.index,
                    status="failed",
                    message="Tempo máximo da playlist atingido.",
                    progress=100,
                )
                continue
            video_url = f"https://www.youtube.com/watch?v={item.video_id}"
            file_name = f"faixa-{item.index:02d}.mp3"
            try:
                download_audio(
                    job_id,
                    video_url,
                    str(job.directory / f"faixa-{item.index:02d}.%(ext)s"),
                    item_index=item.index,
                    deadline=deadline,
                )
                store.update_playlist_item(
                    job_id,
                    item.index,
                    status="completed",
                    message="MP3 pronto para baixar.",
                    progress=100,
                    file_name=file_name,
                )
            except Exception as error:
                logger.error("Playlist item failed (%s)", type(error).__name__)
                store.update_playlist_item(
                    job_id,
                    item.index,
                    status="failed",
                    message="Não foi possível converter esta faixa.",
                    progress=100,
                )

        job = store.get(job_id)
        completed_count = sum(item.status == "completed" for item in job.items) if job else 0
        status: JobStatus = "completed" if completed_count else "failed"
        store.update(
            job_id,
            status=status,
            message=f"Concluído: {completed_count} de {len(items)} faixas disponíveis.",
            progress=100,
        )
    except PlaylistError as error:
        store.update(job_id, status="failed", message=str(error))
    except Exception as error:
        logger.error("Playlist failed (%s)", type(error).__name__)
        store.update(
            job_id,
            status="failed",
            message="Não foi possível processar a playlist. Confira se ela é pública e respeita os limites.",
        )
    schedule_job_expiration()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/shorten", status_code=201)
async def shorten_link(request: Request) -> dict[str, Any]:
    try:
        payload = await request.json()
    except ValueError as error:
        raise HTTPException(status_code=400, detail="Envie um corpo JSON válido.") from error

    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Envie um objeto JSON.")

    url = payload.get("url")
    custom_slug = payload.get("custom_slug")
    website_hp = payload.get("website_hp", "")
    if not isinstance(url, str) or not is_valid_short_url(url):
        raise HTTPException(
            status_code=400,
            detail="Informe uma URL HTTP ou HTTPS válida.",
        )
    if custom_slug is not None and (
        not isinstance(custom_slug, str)
        or (custom_slug and not SHORT_SLUG_PATTERN.fullmatch(custom_slug))
    ):
        raise HTTPException(
            status_code=400,
            detail="O apelido deve ter de 3 a 25 caracteres: letras, números, hífen ou sublinhado.",
        )
    if not isinstance(website_hp, str):
        raise HTTPException(status_code=400, detail="Campo de formulário inválido.")
    if website_hp.strip():
        raise HTTPException(status_code=400, detail="Solicitação recusada.")

    client_ip = request.client.host if request.client is not None else "unknown"
    check_shorten_rate_limit(client_ip)
    collection = get_links_collection()

    for _ in range(5):
        slug = custom_slug or secrets.token_urlsafe(6)
        document = {
            "slug": slug,
            "original_url": url,
            "clicks": 0,
            "created_at": datetime.now(timezone.utc),
        }
        try:
            collection.insert_one(document)
        except DuplicateKeyError as error:
            if custom_slug:
                raise HTTPException(
                    status_code=409,
                    detail="Este apelido já está em uso. Escolha outro.",
                ) from error
            continue
        except PyMongoError as error:
            logger.exception("Could not save a short link")
            raise HTTPException(
                status_code=503,
                detail="Não foi possível salvar o link no banco de dados.",
            ) from error

        base_url = os.environ.get("PUBLIC_BASE_URL", "").strip().rstrip("/")
        if not base_url:
            base_url = str(request.base_url).rstrip("/")
        return {
            "slug": slug,
            "short_url": f"{base_url}/{slug}",
            "original_url": url,
            "clicks": 0,
        }

    raise HTTPException(
        status_code=503,
        detail="Não foi possível reservar um apelido único. Tente novamente.",
    )


@app.get("/api/stats/{slug}")
def link_stats(slug: str) -> dict[str, Any]:
    link = get_link_or_404(slug)
    created_at = link["created_at"]
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return {
        "slug": link["slug"],
        "original_url": link["original_url"],
        "clicks": link["clicks"],
        "created_at": created_at.isoformat(),
    }


class DriveConfirmationFormParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.forms: list[dict[str, Any]] = []
        self._current_form: dict[str, Any] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "form":
            self._current_form = {
                "action": attributes.get("action"),
                "method": (attributes.get("method") or "get").lower(),
                "fields": {},
            }
            self.forms.append(self._current_form)
        elif tag == "input" and self._current_form is not None:
            name = attributes.get("name")
            if name:
                self._current_form["fields"][name] = attributes.get("value") or ""

    def handle_endtag(self, tag: str) -> None:
        if tag == "form":
            self._current_form = None


def _validate_drive_download_url(url: str) -> None:
    parsed_url = urlsplit(url)
    if parsed_url.port not in (None, 443):
        raise HTTPException(
            status_code=502,
            detail="O Google Drive retornou um destino de download inválido.",
        )
    if (
        parsed_url.scheme != "https"
        or parsed_url.hostname not in DRIVE_DOWNLOAD_HOSTS
        or parsed_url.username is not None
        or parsed_url.password is not None
    ):
        raise HTTPException(
            status_code=502,
            detail="O Google Drive retornou um destino de download inválido.",
        )


def _normalize_drive_download_url(url: str) -> str:
    parsed_url = urlsplit(url)
    if parsed_url.hostname not in DRIVE_DOWNLOAD_HOSTS:
        return url

    file_ids = parse_qs(parsed_url.query).get("id", [])
    if not file_ids:
        match = re.search(r"/file/d/([A-Za-z0-9_-]+)", parsed_url.path)
        if match:
            file_ids = [match.group(1)]
    if not file_ids or not re.fullmatch(r"[A-Za-z0-9_-]+", file_ids[0]):
        raise HTTPException(
            status_code=503,
            detail="A URL do Google Drive não contém um ID de arquivo válido.",
        )
    return f"https://drive.google.com/uc?export=download&id={file_ids[0]}"


def _open_drive_download(url: str):
    request = UrlRequest(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; BaixadorMP3/1.0)"},
    )
    response = urlopen(request, timeout=INSTALLER_DOWNLOAD_TIMEOUT_SECONDS)
    try:
        _validate_drive_download_url(response.geturl())
    except HTTPException:
        response.close()
        raise
    content_type = response.headers.get("Content-Type", "").lower()
    if "text/html" not in content_type:
        return response

    confirmation_html = response.read(MAX_DRIVE_CONFIRMATION_HTML_BYTES + 1)
    response.close()
    if len(confirmation_html) > MAX_DRIVE_CONFIRMATION_HTML_BYTES:
        raise HTTPException(
            status_code=502,
            detail="A página de confirmação do Google Drive é maior que o esperado.",
        )

    parser = DriveConfirmationFormParser()
    parser.feed(confirmation_html.decode("utf-8", errors="replace"))
    form = next(
        (
            candidate
            for candidate in parser.forms
            if candidate["action"] and "confirm" in candidate["fields"]
        ),
        None,
    )
    if form is None:
        raise HTTPException(
            status_code=502,
            detail="O Google Drive não forneceu um download acessível. Verifique o compartilhamento do arquivo.",
        )

    action_url = urljoin(response.geturl(), form["action"])
    _validate_drive_download_url(action_url)
    encoded_fields = urlencode(form["fields"])
    if form["method"] == "post":
        confirmation_request = UrlRequest(
            action_url,
            data=encoded_fields.encode("ascii"),
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "User-Agent": "Mozilla/5.0 (compatible; BaixadorMP3/1.0)",
            },
            method="POST",
        )
    else:
        separator = "&" if urlsplit(action_url).query else "?"
        confirmation_request = UrlRequest(
            f"{action_url}{separator}{encoded_fields}",
            headers={"User-Agent": "Mozilla/5.0 (compatible; BaixadorMP3/1.0)"},
        )

    confirmed_response = urlopen(
        confirmation_request,
        timeout=INSTALLER_DOWNLOAD_TIMEOUT_SECONDS,
    )
    try:
        _validate_drive_download_url(confirmed_response.geturl())
    except HTTPException:
        confirmed_response.close()
        raise
    if "text/html" in confirmed_response.headers.get("Content-Type", "").lower():
        confirmed_response.close()
        raise HTTPException(
            status_code=502,
            detail="O Google Drive não liberou o arquivo para download. Confira as permissões e a cota do Drive.",
        )
    return confirmed_response


def _stream_drive_installer(url: str, filename: str, media_type: str) -> StreamingResponse:
    try:
        url = _normalize_drive_download_url(url)
        _validate_drive_download_url(url)
        upstream = _open_drive_download(url)
    except HTTPException:
        raise
    except (OSError, URLError, TimeoutError, ValueError) as error:
        logger.warning("Could not open installer from Google Drive: %s", error)
        raise HTTPException(
            status_code=502,
            detail="Não foi possível iniciar o download no Google Drive. Tente novamente mais tarde.",
        ) from error

    headers = {
        "Content-Disposition": f'attachment; filename="{filename}"',
        "Cache-Control": "no-store",
    }
    content_length = upstream.headers.get("Content-Length")
    if content_length and content_length.isdigit():
        headers["Content-Length"] = content_length

    def stream_content():
        try:
            while chunk := upstream.read(64 * 1024):
                yield chunk
        finally:
            upstream.close()

    return StreamingResponse(
        stream_content(),
        media_type=media_type,
        headers=headers,
    )


def installer_response(
    installer_path: Path,
    filename: str,
    media_type: str,
    redirect_url_env: str,
    default_redirect_url: str = "",
) -> Response:
    # URL de redirecionamento tem prioridade sobre o arquivo local: em
    # producao os instaladores sao baixados direto do GitHub. Definir a
    # variavel de ambiente vazia desativa o redirecionamento e volta a
    # servir o arquivo local (uso em desenvolvimento).
    if redirect_url_env in os.environ:
        redirect_url = os.environ[redirect_url_env].strip()
    else:
        redirect_url = default_redirect_url
    if redirect_url:
        try:
            parsed_url = urlsplit(redirect_url)
            if parsed_url.scheme != "https" or not parsed_url.hostname:
                raise ValueError("Installer redirect URLs must use HTTPS.")
            _ = parsed_url.port
        except ValueError as error:
            logger.error("Invalid %s configuration", redirect_url_env)
            raise HTTPException(
                status_code=503,
                detail=f"A configuração {redirect_url_env} deve ser uma URL HTTPS válida.",
            ) from error
        if parsed_url.hostname in DRIVE_DOWNLOAD_HOSTS:
            return _stream_drive_installer(redirect_url, filename, media_type)
        return RedirectResponse(redirect_url, status_code=307)

    if installer_path.is_file():
        return FileResponse(
            installer_path,
            media_type=media_type,
            filename=filename,
            headers={"Cache-Control": "public, max-age=3600"},
        )

    logger.error("Configured installer file is unavailable: %s", installer_path)
    raise HTTPException(
        status_code=404,
        detail=f"O instalador {filename} não está disponível no servidor.",
    )


@app.get("/api/installers/windows")
def windows_installer() -> Response:
    return installer_response(
        WINDOWS_INSTALLER_PATH,
        "BaixadorMP3-Setup.exe",
        "application/vnd.microsoft.portable-executable",
        "WINDOWS_INSTALLER_URL",
        DEFAULT_WINDOWS_INSTALLER_URL,
    )


@app.get("/api/installers/android")
def android_installer() -> Response:
    return installer_response(
        ANDROID_INSTALLER_PATH,
        "BaixadorMP3.apk",
        "application/vnd.android.package-archive",
        "ANDROID_INSTALLER_URL",
        DEFAULT_ANDROID_INSTALLER_URL,
    )


@app.post("/api/downloads", status_code=202)
def create_download(
    payload: DownloadRequest,
    background_tasks: BackgroundTasks,
    request: Request,
) -> dict[str, str]:
    url = payload.url.strip()
    if not is_supported_youtube_url(url):
        raise HTTPException(
            status_code=422,
            detail="Informe um link HTTPS de vídeo individual do YouTube.",
        )

    client = request.client.host if request.client is not None else "unknown"
    job = store.create(client)
    background_tasks.add_task(run_download, job.id, url)
    return {"id": job.id, "status": job.status}


@app.post("/api/playlists", status_code=202)
def create_playlist(
    payload: DownloadRequest,
    background_tasks: BackgroundTasks,
    request: Request,
) -> dict[str, str]:
    url = payload.url.strip()
    if not is_supported_youtube_playlist_url(url):
        raise HTTPException(
            status_code=422,
            detail="Informe um link HTTPS de playlist pública do YouTube.",
        )

    client = request.client.host if request.client is not None else "unknown"
    job = store.create(client, kind="playlist")
    background_tasks.add_task(run_playlist, job.id, url)
    return {"id": job.id, "status": job.status}


@app.post("/api/video-conversions", status_code=202)
async def create_video_conversion(
    background_tasks: BackgroundTasks,
    request: Request,
    output_format: str,
) -> dict[str, str]:
    if output_format not in VIDEO_OUTPUT_FORMATS:
        raise HTTPException(
            status_code=422,
            detail="Formato inválido. Escolha GIF, MP4, WebM, MP3 ou WAV.",
        )

    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if not (content_type.startswith("video/") or content_type == "application/octet-stream"):
        raise HTTPException(
            status_code=415,
            detail="Envie um arquivo de vídeo compatível.",
        )

    client = request.client.host if request.client is not None else "unknown"
    job = store.create(client, kind="conversion", output_format=output_format)
    try:
        size = 0
        input_path = job.directory / "input-video"
        with input_path.open("wb") as uploaded_file:
            async for chunk in request.stream():
                size += len(chunk)
                if size > MAX_FILE_SIZE_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail="O vídeo ultrapassa o limite de 200 MB.",
                    )
                uploaded_file.write(chunk)

        if size == 0:
            raise HTTPException(status_code=400, detail="Selecione um arquivo de vídeo.")

        background_tasks.add_task(convert_video, job.id, output_format)
        return {"id": job.id, "status": job.status}
    except Exception:
        store.discard(job.id)
        raise


@app.get("/api/downloads/{job_id}")
def download_status(job_id: str) -> dict[str, Any]:
    job = get_job_or_404(job_id)
    result: dict[str, Any] = {
        "id": job.id,
        "status": job.status,
        "message": job.message,
        "progress": job.progress,
    }
    if job.kind == "conversion":
        result["kind"] = "conversion"
        result["output_format"] = job.output_format
    if job.kind == "playlist":
        result["kind"] = "playlist"
        result["items"] = [
            {
                "index": item.index,
                "title": item.title,
                "status": item.status,
                "message": item.message,
                "progress": item.progress,
                "file_url": (
                    f"/api/downloads/{job.id}/files/{item.index}"
                    if item.status == "completed"
                    else None
                ),
            }
            for item in job.items
        ]
    return result


@app.get("/api/downloads/{job_id}/file")
def download_file(job_id: str) -> FileResponse:
    job = get_job_or_404(job_id)
    if job.kind == "conversion":
        if job.output_format not in VIDEO_OUTPUT_FORMATS:
            raise HTTPException(status_code=404, detail="Conversão não encontrada.")
        conversion = VIDEO_OUTPUT_FORMATS[job.output_format]
        output_file = job.directory / f"converted.{job.output_format}"
        if job.status != "completed":
            raise HTTPException(status_code=409, detail="A conversão ainda não está pronta.")
        if not output_file.is_file():
            raise HTTPException(status_code=410, detail="O arquivo temporário não está mais disponível.")
        return FileResponse(
            output_file,
            media_type=conversion["media_type"],
            filename=conversion["filename"],
            headers={"Cache-Control": "no-store"},
        )
    if job.kind != "video":
        raise HTTPException(status_code=404, detail="Download não encontrado.")
    if job.status != "completed":
        raise HTTPException(status_code=409, detail="O MP3 ainda não está pronto.")

    audio_file = job.directory / "audio.mp3"
    if not audio_file.is_file():
        raise HTTPException(status_code=410, detail="O arquivo temporário não está mais disponível.")

    return FileResponse(
        audio_file,
        media_type="audio/mpeg",
        filename="baixado.mp3",
        headers={"Cache-Control": "no-store"},
    )


@app.get("/api/downloads/{job_id}/files/{item_index}")
def download_playlist_file(job_id: str, item_index: int) -> FileResponse:
    job = get_job_or_404(job_id)
    if job.kind != "playlist" or not 1 <= item_index <= len(job.items):
        raise HTTPException(status_code=404, detail="Faixa não encontrada.")

    item = job.items[item_index - 1]
    if item.status != "completed" or item.file_name is None:
        raise HTTPException(status_code=409, detail="A faixa ainda não está pronta.")

    audio_file = job.directory / item.file_name
    if not audio_file.is_file():
        raise HTTPException(status_code=410, detail="O arquivo temporário não está mais disponível.")

    return FileResponse(
        audio_file,
        media_type="audio/mpeg",
        filename=f"faixa-{item.index:02d}.mp3",
        headers={"Cache-Control": "no-store"},
    )


@app.get("/{slug}")
def redirect_short_link(slug: str) -> RedirectResponse:
    if not SHORT_SLUG_PATTERN.fullmatch(slug):
        raise HTTPException(status_code=404, detail="Link não encontrado.")
    try:
        link = get_links_collection().find_one_and_update(
            {"slug": slug},
            {"$inc": {"clicks": 1}},
            return_document=ReturnDocument.AFTER,
        )
    except PyMongoError as error:
        logger.exception("Could not update short-link click count")
        raise HTTPException(
            status_code=503,
            detail="O banco de dados do encurtador está indisponível.",
        ) from error
    if link is None:
        raise HTTPException(status_code=404, detail="Link não encontrado.")
    if not is_valid_short_url(link["original_url"]):
        logger.error("Stored short link has an invalid destination")
        raise HTTPException(status_code=410, detail="O destino deste link não é válido.")
    return RedirectResponse(link["original_url"], status_code=307)
