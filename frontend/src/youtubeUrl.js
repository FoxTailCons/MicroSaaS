const YOUTUBE_HOSTS = new Set([
  "youtube.com",
  "www.youtube.com",
  "m.youtube.com",
  "music.youtube.com",
  "youtu.be",
]);

export function isSupportedYoutubeUrl(value) {
  if (!value || value.length > 2048 || value !== value.trim()) return false;

  let url;
  try {
    url = new URL(value);
  } catch {
    return false;
  }

  if (
    url.protocol !== "https:" ||
    !YOUTUBE_HOSTS.has(url.hostname) ||
    url.username ||
    url.password ||
    url.port
  ) {
    return false;
  }

  const segments = url.pathname.split("/").filter(Boolean);
  if (url.hostname === "youtu.be") return segments.length === 1;
  if (url.pathname === "/watch") return Boolean(url.searchParams.get("v"));
  if (url.pathname === "/playlist") return Boolean(url.searchParams.get("list"));
  return segments.length === 2 && ["shorts", "live", "embed"].includes(segments[0]);
}
