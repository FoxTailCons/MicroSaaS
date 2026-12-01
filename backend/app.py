import logging
import os
import re
import shutil
import tempfile
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field, replace
from pathlib import Path
from threading import Lock, Timer
from typing import Any, Literal
from urllib.parse import parse_qs, urlsplit

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

logger = logging.getLogger("baixador")

MAX_URL_LENGTH = 2048
MAX_DURATION_SECONDS = 2 * 60 * 60
MAX_FILE_SIZE_BYTES = 200 * 1024 * 1024
MAX_REQUESTS_PER_IP = 3
RATE_WINDOW_SECONDS = 15 * 60
FILE_RETENTION_SECONDS = 30 * 60
MAX_DOWNLOAD_SECONDS = 30 * 60
MAX_PLAYLIST_PROCESSING_SECONDS = 6 * 60 * 60
MAX_PLAYLIST_ITEMS = 120
MAX_PLAYLIST_TOTAL_DURATION_SECONDS = 10 * 60 * 60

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
    kind: Literal["video", "playlist"] = "video"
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
        kind: Literal["video", "playlist"] = "video",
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


@app.get("/api/downloads/{job_id}")
def download_status(job_id: str) -> dict[str, Any]:
    job = get_job_or_404(job_id)
    result: dict[str, Any] = {
        "id": job.id,
        "status": job.status,
        "message": job.message,
        "progress": job.progress,
    }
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
