import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as backend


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
