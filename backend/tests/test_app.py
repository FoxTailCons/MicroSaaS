import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from pymongo.errors import DuplicateKeyError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as backend


class InstallerRootTests(unittest.TestCase):
    def test_uses_app_installers_directory_when_running_in_container(self) -> None:
        self.assertEqual(
            backend._default_desktop_installer_root(Path("/app/app.py")),
            Path("/app/installers"),
        )

    def test_preserves_sibling_installer_directory_for_local_project(self) -> None:
        app_file = Path(
            "C:/Users/test/Documents/Baixador de MP3/backend/app.py"
        )
        self.assertEqual(
            backend._default_desktop_installer_root(app_file),
            Path(
                "C:/Users/test/Documents/"
                "Baixador de MP3-windows-desktop-installer"
            ),
        )


class FakeShortLinkCollection:
    def __init__(self) -> None:
        self.documents: dict[str, dict] = {}

    def insert_one(self, document: dict) -> None:
        if document["slug"] in self.documents:
            raise DuplicateKeyError("duplicate slug")
        self.documents[document["slug"]] = dict(document)

    def find_one(self, query: dict) -> dict | None:
        return self.documents.get(query["slug"])

    def find_one_and_update(
        self,
        query: dict,
        update: dict,
        return_document: object,
    ) -> dict | None:
        document = self.documents.get(query["slug"])
        if document is None:
            return None
        document["clicks"] += update["$inc"]["clicks"]
        return dict(document)


class YouTubeUrlTests(unittest.TestCase):
    def test_accepts_single_video_links(self) -> None:
        urls = [
            "https://youtu.be/video-id",
            "https://www.youtube.com/watch?v=video-id",
            "https://m.youtube.com/shorts/video-id",
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertTrue(backend.is_supported_youtube_url(url))

    def test_rejects_non_youtube_or_non_video_urls(self) -> None:
        urls = [
            "http://www.youtube.com/watch?v=video-id",
            "https://youtube.com.evil.example/watch?v=video-id",
            "https://youtube.com@evil.example/watch?v=video-id",
            "https://youtube.com:8443/watch?v=video-id",
            "https://www.youtube.com/playlist?list=playlist-id",
            "https://example.com/watch?v=video-id",
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertFalse(backend.is_supported_youtube_url(url))

    def test_accepts_only_youtube_playlist_urls(self) -> None:
        self.assertTrue(
            backend.is_supported_youtube_playlist_url(
                "https://www.youtube.com/playlist?list=PLabcdefghij"
            )
        )
        for url in [
            "https://example.com/playlist?list=PLabcdefghij",
            "https://www.youtube.com/playlist",
            "https://www.youtube.com/watch?v=abcdefghijk",
        ]:
            with self.subTest(url=url):
                self.assertFalse(backend.is_supported_youtube_playlist_url(url))


class DownloadApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_store = backend.store
        backend.store = backend.JobStore(Path(self.temp_dir.name))
        self.client = TestClient(backend.app)

    def tearDown(self) -> None:
        backend.store = self.original_store
        self.temp_dir.cleanup()

    @patch("app.run_download")
    def test_rejects_unsupported_source_before_scheduling(self, run_download) -> None:
        response = self.client.post(
            "/api/downloads",
            json={"url": "https://example.com/video"},
        )
        self.assertEqual(response.status_code, 422)
        run_download.assert_not_called()

    @patch("app.run_download")
    def test_creates_one_job_and_rejects_concurrent_work(self, run_download) -> None:
        response = self.client.post(
            "/api/downloads",
            json={"url": "https://youtu.be/video-id"},
        )
        self.assertEqual(response.status_code, 202)
        job_id = response.json()["id"]
        self.assertRegex(job_id, r"^[a-f0-9]{48}$")
        self.assertEqual(
            self.client.get(f"/api/downloads/{job_id}").json()["status"],
            "queued",
        )
        run_download.assert_called_once()

        second = self.client.post(
            "/api/downloads",
            json={"url": "https://youtu.be/another-video"},
        )
        self.assertEqual(second.status_code, 429)

    def test_unknown_job_id_does_not_expose_files(self) -> None:
        response = self.client.get("/api/downloads/not-a-job")
        self.assertEqual(response.status_code, 404)

    @patch("app.run_playlist")
    def test_creates_a_playlist_job(self, run_playlist) -> None:
        response = self.client.post(
            "/api/playlists",
            json={"url": "https://www.youtube.com/playlist?list=PLabcdefghij"},
        )

        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json()["status"], "queued")
        run_playlist.assert_called_once()

    @patch("app.run_playlist")
    def test_rejects_non_youtube_playlist_before_scheduling(self, run_playlist) -> None:
        response = self.client.post(
            "/api/playlists",
            json={"url": "https://example.com/playlist?list=PLabcdefghij"},
        )

        self.assertEqual(response.status_code, 422)
        run_playlist.assert_not_called()


class VideoConversionApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_store = backend.store
        backend.store = backend.JobStore(Path(self.temp_dir.name))
        self.client = TestClient(backend.app)

    def tearDown(self) -> None:
        backend.store = self.original_store
        self.temp_dir.cleanup()

    @patch("app.convert_video")
    def test_creates_conversion_job_for_uploaded_video(self, convert_video) -> None:
        response = self.client.post(
            "/api/video-conversions",
            params={"output_format": "gif"},
            content=b"video-data",
            headers={"Content-Type": "video/mp4"},
        )

        self.assertEqual(response.status_code, 202)
        job_id = response.json()["id"]
        job = backend.store.get(job_id)
        self.assertEqual(job.kind, "conversion")
        self.assertEqual(job.output_format, "gif")
        self.assertEqual((job.directory / "input-video").read_bytes(), b"video-data")
        convert_video.assert_called_once_with(job_id, "gif")

    @patch("app.convert_video")
    def test_rejects_unsupported_format_and_content_type(self, convert_video) -> None:
        unsupported_format = self.client.post(
            "/api/video-conversions",
            params={"output_format": "exe"},
            content=b"video-data",
            headers={"Content-Type": "video/mp4"},
        )
        unsupported_content = self.client.post(
            "/api/video-conversions",
            params={"output_format": "gif"},
            content=b"not-video",
            headers={"Content-Type": "text/plain"},
        )

        self.assertEqual(unsupported_format.status_code, 422)
        self.assertEqual(unsupported_content.status_code, 415)
        convert_video.assert_not_called()

    def test_conversion_worker_creates_selected_output(self) -> None:
        job = backend.store.create("test-client", kind="conversion", output_format="gif")
        (job.directory / "input-video").write_bytes(b"video-data")

        def fake_run(command, **_kwargs):
            if command[0] == "ffprobe.exe":
                return subprocess.CompletedProcess(
                    command,
                    0,
                    stdout='{"format":{"duration":"12"},"streams":[{"codec_type":"video"}]}',
                )
            Path(command[-1]).write_bytes(b"GIF89a")
            return subprocess.CompletedProcess(command, 0)

        with (
            patch("app.shutil.which", side_effect=lambda name: f"{name}.exe"),
            patch("app.subprocess.run", side_effect=fake_run),
            patch("app.schedule_job_expiration"),
        ):
            backend.convert_video(job.id, "gif")

        self.assertEqual(backend.store.get(job.id).status, "completed")
        self.assertEqual((job.directory / "converted.gif").read_bytes(), b"GIF89a")

    def test_completed_conversion_can_be_downloaded(self) -> None:
        job = backend.store.create("test-client", kind="conversion", output_format="gif")
        output = job.directory / "converted.gif"
        output.write_bytes(b"GIF89a")
        backend.store.update(job.id, status="completed", message="Pronto.")

        response = self.client.get(f"/api/downloads/{job.id}/file")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "image/gif")
        self.assertEqual(response.content, b"GIF89a")


class ShortLinkApiTests(unittest.TestCase):
    def setUp(self) -> None:
        backend.shorten_requests.clear()
        self.collection = FakeShortLinkCollection()
        self.collection_patch = patch.object(
            backend,
            "get_links_collection",
            return_value=self.collection,
        )
        self.collection_patch.start()
        self.addCleanup(self.collection_patch.stop)
        self.client = TestClient(backend.app)

    def test_creates_link_returns_contract_and_tracks_redirect_clicks(self) -> None:
        response = self.client.post(
            "/api/shorten",
            json={
                "url": "https://example.com/a-page",
                "custom_slug": "my-link",
                "website_hp": "",
            },
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json(),
            {
                "slug": "my-link",
                "short_url": "http://testserver/my-link",
                "original_url": "https://example.com/a-page",
                "clicks": 0,
            },
        )

        stats = self.client.get("/api/stats/my-link")
        self.assertEqual(stats.status_code, 200)
        self.assertEqual(
            set(stats.json()),
            {"slug", "original_url", "clicks", "created_at"},
        )
        self.assertEqual(stats.json()["clicks"], 0)
        self.assertTrue(stats.json()["created_at"].endswith("+00:00"))

        redirect = self.client.get("/my-link", follow_redirects=False)
        self.assertEqual(redirect.status_code, 307)
        self.assertEqual(redirect.headers["location"], "https://example.com/a-page")
        self.assertEqual(self.client.get("/api/stats/my-link").json()["clicks"], 1)

    def test_rejects_bad_urls_slugs_and_honeypot(self) -> None:
        for payload in [
            {"url": "javascript:alert(1)"},
            {"url": "https://example.com", "custom_slug": "x"},
            {"url": "https://example.com", "website_hp": "filled"},
        ]:
            with self.subTest(payload=payload):
                response = self.client.post("/api/shorten", json=payload)
                self.assertEqual(response.status_code, 400)
        self.assertEqual(self.collection.documents, {})

    def test_duplicate_custom_slug_returns_conflict(self) -> None:
        self.collection.documents["used"] = {
            "slug": "used",
            "original_url": "https://example.com",
            "clicks": 0,
        }
        response = self.client.post(
            "/api/shorten",
            json={"url": "https://example.com", "custom_slug": "used"},
        )
        self.assertEqual(response.status_code, 409)

    def test_rate_limit_returns_429(self) -> None:
        with patch.object(backend, "SHORTEN_REQUESTS_PER_IP", 1):
            first = self.client.post(
                "/api/shorten",
                json={"url": "https://example.com", "custom_slug": "first"},
            )
            second = self.client.post(
                "/api/shorten",
                json={"url": "https://example.com", "custom_slug": "second"},
            )
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 429)

    def test_stats_and_redirect_return_not_found_for_unknown_slug(self) -> None:
        self.assertEqual(self.client.get("/api/stats/missing").status_code, 404)
        self.assertEqual(
            self.client.get("/missing", follow_redirects=False).status_code,
            404,
        )


class ShortLinkConfigurationTests(unittest.TestCase):
    def test_shortener_reports_missing_mongodb_configuration(self) -> None:
        client = TestClient(backend.app)
        with patch.object(backend, "MONGODB_URI", ""), patch.object(
            backend,
            "mongo_collection",
            None,
        ):
            response = client.post(
                "/api/shorten",
                json={"url": "https://example.com"},
            )
        self.assertEqual(response.status_code, 503)
        self.assertIn("MONGODB_URI", response.json()["detail"])


class InstallerApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.client = TestClient(backend.app)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_serves_configured_windows_and_android_files(self) -> None:
        temp_path = Path(self.temp_dir.name)
        windows_path = temp_path / "installer.exe"
        android_path = temp_path / "installer.apk"
        windows_path.write_bytes(b"windows-installer")
        android_path.write_bytes(b"android-installer")

        with (
            patch.object(backend, "WINDOWS_INSTALLER_PATH", windows_path),
            patch.object(backend, "ANDROID_INSTALLER_PATH", android_path),
            patch.dict(
                "os.environ",
                {
                    "WINDOWS_INSTALLER_URL": "https://downloads.example/installer.exe",
                    "ANDROID_INSTALLER_URL": "https://downloads.example/installer.apk",
                },
            ),
        ):
            windows = self.client.get("/api/installers/windows")
            android = self.client.get("/api/installers/android")

        self.assertEqual(windows.status_code, 200)
        self.assertEqual(windows.content, b"windows-installer")
        self.assertIn("BaixadorMP3-Setup.exe", windows.headers["content-disposition"])
        self.assertEqual(android.status_code, 200)
        self.assertEqual(android.content, b"android-installer")
        self.assertIn("BaixadorMP3.apk", android.headers["content-disposition"])

    def test_redirects_to_configured_https_asset_url(self) -> None:
        missing_path = Path(self.temp_dir.name) / "missing.exe"
        with patch.object(backend, "WINDOWS_INSTALLER_PATH", missing_path), patch.dict(
            "os.environ", {"WINDOWS_INSTALLER_URL": "https://downloads.example/installer.exe"}
        ):
            response = self.client.get(
                "/api/installers/windows",
                follow_redirects=False,
            )
        self.assertEqual(response.status_code, 307)
        self.assertEqual(response.headers["location"], "https://downloads.example/installer.exe")

    def test_streams_drive_file_after_confirmation_without_redirecting(self) -> None:
        class FakeUpstream:
            def __init__(self, content: bytes, content_type: str) -> None:
                self.content = content
                self.headers = {
                    "Content-Type": content_type,
                    "Content-Length": str(len(content)),
                }
                self.closed = False

            def read(self, size: int = -1) -> bytes:
                content, self.content = self.content[:size], self.content[size:]
                return content

            def geturl(self) -> str:
                return "https://drive.google.com/uc?export=download&id=drive-file-id"

            def close(self) -> None:
                self.closed = True

        confirmation_page = b"""
            <form id="download-form" action="https://drive.usercontent.google.com/download" method="get">
              <input name="id" value="drive-file-id">
              <input name="export" value="download">
              <input name="confirm" value="t">
              <input name="uuid" value="confirmation-token">
            </form>
        """
        page_response = FakeUpstream(confirmation_page, "text/html; charset=utf-8")
        file_response = FakeUpstream(b"installer-data", "application/octet-stream")
        shared_url = "https://drive.google.com/file/d/drive-file-id/view?usp=drive_link"

        with patch.dict("os.environ", {"WINDOWS_INSTALLER_URL": shared_url}), patch(
            "app.urlopen",
            side_effect=[page_response, file_response],
        ) as open_url, patch.object(
            backend, "WINDOWS_INSTALLER_PATH", Path(self.temp_dir.name) / "missing.exe"
        ):
            response = self.client.get("/api/installers/windows")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"installer-data")
        self.assertEqual(
            response.headers["content-disposition"],
            'attachment; filename="BaixadorMP3-Setup.exe"',
        )
        self.assertEqual(
            open_url.call_args_list[0].args[0].full_url,
            "https://drive.google.com/uc?export=download&id=drive-file-id",
        )
        confirmation_request = open_url.call_args_list[1].args[0]
        self.assertIn("confirm=t", confirmation_request.full_url)
        self.assertIn("uuid=confirmation-token", confirmation_request.full_url)
        self.assertTrue(page_response.closed)
        self.assertTrue(file_response.closed)

    def test_reports_drive_file_without_public_download_permission(self) -> None:
        class FakeUpstream:
            headers = {"Content-Type": "text/html"}

            def read(self, size: int) -> bytes:
                return b"<html>Permission denied</html>"

            def geturl(self) -> str:
                return "https://drive.google.com/uc?export=download&id=drive-file-id"

            def close(self) -> None:
                pass

        shared_url = "https://drive.google.com/file/d/drive-file-id/view"
        with patch.dict("os.environ", {"ANDROID_INSTALLER_URL": shared_url}), patch(
            "app.urlopen", return_value=FakeUpstream()
        ), patch.object(
            backend, "ANDROID_INSTALLER_PATH", Path(self.temp_dir.name) / "missing.apk"
        ):
            response = self.client.get("/api/installers/android")

        self.assertEqual(response.status_code, 502)
        self.assertIn("compartilhamento", response.json()["detail"])

    def test_reports_missing_installer(self) -> None:
        with patch.object(
            backend,
            "ANDROID_INSTALLER_PATH",
            Path(self.temp_dir.name) / "missing.apk",
        ), patch.dict("os.environ", {"ANDROID_INSTALLER_URL": ""}):
            response = self.client.get("/api/installers/android")
        self.assertEqual(response.status_code, 404)


class JobStoreTests(unittest.TestCase):
    def test_limits_requests_per_client(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            store = backend.JobStore(Path(temp_dir))
            for _ in range(backend.MAX_REQUESTS_PER_IP):
                job = store.create("192.0.2.1")
                store.update(job.id, status="failed", message="failed")

            with self.assertRaises(backend.HTTPException) as raised:
                store.create("192.0.2.1")

            self.assertEqual(raised.exception.status_code, 429)

    def test_expired_job_is_removed_from_disk_and_memory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            store = backend.JobStore(Path(temp_dir))
            job = store.create("192.0.2.2")
            store.update(job.id, status="completed", message="ready")

            with patch.object(backend, "FILE_RETENTION_SECONDS", 0):
                self.assertIsNone(store.get(job.id))

            self.assertFalse(job.directory.exists())


class PlaylistWorkerTests(unittest.TestCase):
    def test_downloads_playlist_items_in_order_and_exposes_each_file(self) -> None:
        temp_dir = tempfile.TemporaryDirectory()
        original_store = backend.store
        self.addCleanup(temp_dir.cleanup)
        self.addCleanup(setattr, backend, "store", original_store)
        backend.store = backend.JobStore(Path(temp_dir.name))
        job = backend.store.create("192.0.2.3", kind="playlist")
        download_order = []
        entries = [
            {"id": "abcdefghijk", "title": "Primeira faixa", "duration": 120},
            {"id": "lmnopqrstuv", "title": "Segunda faixa", "duration": 180},
        ]

        class FakeYoutubeDL:
            def __init__(self, options):
                self.options = options

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def extract_info(self, url, *, download):
                self.assert_playlist_request(url, download)
                return {"title": "Playlist de teste", "entries": entries}

            @staticmethod
            def assert_playlist_request(url, download):
                if url != "https://www.youtube.com/playlist?list=PLabcdefghij":
                    raise AssertionError(f"Unexpected playlist URL: {url}")
                if download is not False:
                    raise AssertionError("Playlist metadata must not download media")

            def download(self, urls):
                url = urls[0]
                video_id = url.split("v=", 1)[1]
                download_order.append(video_id)
                output_file = Path(
                    self.options["outtmpl"].replace("%(ext)s", "mp3")
                )
                output_file.write_bytes(f"MP3:{video_id}".encode())
                return 0

        fake_yt_dlp = type(
            "FakeYtDlp",
            (),
            {
                "YoutubeDL": FakeYoutubeDL,
                "utils": type("utils", (), {"DownloadError": RuntimeError}),
            },
        )

        try:
            with patch.dict(sys.modules, {"yt_dlp": fake_yt_dlp}):
                with patch.object(backend, "schedule_job_expiration"):
                    backend.run_playlist(
                        job.id,
                        "https://www.youtube.com/playlist?list=PLabcdefghij",
                    )

            self.assertEqual(download_order, ["abcdefghijk", "lmnopqrstuv"])
            status = backend.download_status(job.id)
            self.assertEqual(status["status"], "completed")
            self.assertEqual(
                [item["status"] for item in status["items"]],
                ["completed", "completed"],
            )
            client = TestClient(backend.app)
            first_file = client.get(f"/api/downloads/{job.id}/files/1")
            second_file = client.get(f"/api/downloads/{job.id}/files/2")
            self.assertEqual(first_file.content, b"MP3:abcdefghijk")
            self.assertEqual(second_file.content, b"MP3:lmnopqrstuv")
        finally:
            backend.store = original_store
            temp_dir.cleanup()

    def test_processes_120_five_minute_tracks_within_playlist_deadline(self) -> None:
        temp_dir = tempfile.TemporaryDirectory()
        original_store = backend.store
        self.addCleanup(temp_dir.cleanup)
        self.addCleanup(setattr, backend, "store", original_store)
        backend.store = backend.JobStore(Path(temp_dir.name))
        job = backend.store.create("192.0.2.5", kind="playlist")
        entries = [
            {
                "id": f"{index:011d}",
                "title": f"Faixa {index}",
                "duration": 5 * 60,
            }
            for index in range(1, 121)
        ]
        download_order = []
        clock = [0.0]

        class FakeYoutubeDL:
            def __init__(self, options):
                self.options = options

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def extract_info(self, _url, *, download):
                if download is not False:
                    raise AssertionError("Playlist metadata must not download media")
                if self.options["playlistend"] != 121:
                    raise AssertionError("Playlist metadata must allow 120 items")
                return {"entries": entries}

            def download(self, urls):
                video_id = urls[0].split("v=", 1)[1]
                download_order.append(video_id)
                output_file = Path(
                    self.options["outtmpl"].replace("%(ext)s", "mp3")
                )
                output_file.write_bytes(b"mp3")
                clock[0] += 2 * 60
                return 0

        fake_yt_dlp = type(
            "FakeYtDlp",
            (),
            {
                "YoutubeDL": FakeYoutubeDL,
                "utils": type("utils", (), {"DownloadError": RuntimeError}),
            },
        )

        with (
            patch.dict(sys.modules, {"yt_dlp": fake_yt_dlp}),
            patch.object(backend, "schedule_job_expiration"),
            patch.object(backend.time, "monotonic", side_effect=lambda: clock[0]),
        ):
            backend.run_playlist(
                job.id,
                "https://www.youtube.com/playlist?list=PLabcdefghij",
            )
            status = backend.download_status(job.id)

        self.assertEqual(len(download_order), 120)
        self.assertEqual(status["status"], "completed")
        self.assertEqual(len(status["items"]), 120)

    def test_rejects_oversized_playlist_before_starting_any_download(self) -> None:
        temp_dir = tempfile.TemporaryDirectory()
        original_store = backend.store
        self.addCleanup(temp_dir.cleanup)
        self.addCleanup(setattr, backend, "store", original_store)
        backend.store = backend.JobStore(Path(temp_dir.name))
        job = backend.store.create("192.0.2.4", kind="playlist")
        download_order = []
        entries = [
            {"id": "abcdefghijk", "title": "Primeira faixa", "duration": 120},
            {"id": "lmnopqrstuv", "title": "Segunda faixa", "duration": 180},
        ]

        class FakeYoutubeDL:
            def __init__(self, options):
                self.options = options

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def extract_info(self, _url, *, download):
                if download is not False:
                    raise AssertionError("Playlist metadata must not download media")
                return {"entries": entries}

            def download(self, urls):
                download_order.append(urls[0])
                return 0

        fake_yt_dlp = type(
            "FakeYtDlp",
            (),
            {
                "YoutubeDL": FakeYoutubeDL,
                "utils": type("utils", (), {"DownloadError": RuntimeError}),
            },
        )

        try:
            with (
                patch.dict(sys.modules, {"yt_dlp": fake_yt_dlp}),
                patch.object(backend, "MAX_PLAYLIST_ITEMS", 1),
                patch.object(backend, "schedule_job_expiration"),
            ):
                backend.run_playlist(
                    job.id,
                    "https://www.youtube.com/playlist?list=PLabcdefghij",
                )

            self.assertEqual(download_order, [])
            status = backend.download_status(job.id)
            self.assertEqual(status["status"], "failed")
            self.assertIn("limite", status["message"].lower())
        finally:
            backend.store = original_store
            temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
