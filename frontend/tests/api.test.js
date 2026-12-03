import test from "node:test";
import assert from "node:assert/strict";
import {
  createVideoConversion,
  getLinkStats,
  getVideoConversionStatus,
  shortenUrl,
} from "../src/services/api.js";

const originalFetch = globalThis.fetch;

test("shortenUrl sends the backend request shape", async () => {
  let request;
  globalThis.fetch = async (url, options) => {
    request = { url, options };
    return new Response(
      JSON.stringify({
        slug: "demo",
        short_url: "https://short.example/demo",
        original_url: "https://example.com",
        clicks: 0,
      }),
      { status: 201, headers: { "Content-Type": "application/json" } },
    );
  };

  try {
    await shortenUrl({
      url: "https://example.com",
      custom_slug: "",
      website_hp: "",
    });
    assert.equal(request.url, "http://localhost:8000/api/shorten");
    assert.equal(request.options.method, "POST");
    assert.deepEqual(JSON.parse(request.options.body), {
      url: "https://example.com",
      custom_slug: null,
      website_hp: "",
    });
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("stats path encodes the slug and surfaces conflict and rate-limit errors", async () => {
  const requests = [];
  globalThis.fetch = async (url) => {
    requests.push(url);
    if (url.endsWith("/a%2Fb")) {
      return new Response(
        JSON.stringify({ slug: "a/b", original_url: "https://example.com", clicks: 1 }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    }
    return new Response(JSON.stringify({ detail: "Request rejected" }), {
      status: url.endsWith("/api/shorten") ? 409 : 429,
      headers: { "Content-Type": "application/json" },
    });
  };

  try {
    await getLinkStats("a/b");
    assert.equal(requests[0], "http://localhost:8000/api/stats/a%2Fb");
    await assert.rejects(
      shortenUrl({ url: "https://example.com", custom_slug: "used" }),
      /já está em uso/,
    );
    await assert.rejects(getLinkStats("limited"), /Limite de solicitações excedido/);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("video conversion uploads the selected file and retrieves job status", async () => {
  const file = new Blob(["video-data"], { type: "video/mp4" });
  const requests = [];
  globalThis.fetch = async (url, options) => {
    requests.push({ url, options });
    return new Response(JSON.stringify({ id: "job-id", status: "queued" }), {
      status: 202,
      headers: { "Content-Type": "application/json" },
    });
  };

  try {
    await createVideoConversion(file, "gif");
    await getVideoConversionStatus("job/id");
    assert.equal(
      requests[0].url,
      "http://localhost:8000/api/video-conversions?output_format=gif",
    );
    assert.equal(requests[0].options.method, "POST");
    assert.equal(requests[0].options.headers["Content-Type"], "video/mp4");
    assert.equal(requests[0].options.body, file);
    assert.equal(
      requests[1].url,
      "http://localhost:8000/api/downloads/job%2Fid",
    );
  } finally {
    globalThis.fetch = originalFetch;
  }
});
