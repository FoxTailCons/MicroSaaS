import test from "node:test";
import assert from "node:assert/strict";
import { isSupportedYoutubeUrl } from "../src/youtubeUrl.js";

test("accepts HTTPS YouTube video links", () => {
  for (const url of [
    "https://youtu.be/video-id",
    "https://www.youtube.com/watch?v=video-id",
    "https://m.youtube.com/shorts/video-id",
  ]) {
    assert.equal(isSupportedYoutubeUrl(url), true, url);
  }
});

test("rejects other hosts, protocols, and ambiguous hosts", () => {
  for (const url of [
    "http://www.youtube.com/watch?v=video-id",
    "https://youtube.com.evil.example/watch?v=video-id",
    "https://youtube.com@evil.example/watch?v=video-id",
    "https://youtube.com:8443/watch?v=video-id",
    "https://example.com/watch?v=video-id",
  ]) {
    assert.equal(isSupportedYoutubeUrl(url), false, url);
  }
});

test("accepts HTTPS YouTube playlist links with a list ID", () => {
  assert.equal(
    isSupportedYoutubeUrl("https://www.youtube.com/playlist?list=PLabcdefghij"),
    true,
  );
  assert.equal(
    isSupportedYoutubeUrl("https://m.youtube.com/playlist?list=PLabcdefghij"),
    true,
  );
  assert.equal(
    isSupportedYoutubeUrl("https://www.youtube.com/playlist"),
    false,
  );
});
