function escapeWifiValue(value) {
  return value.replace(/[\\;,:"']/g, "\\$&");
}

export function buildQrPayload({
  type,
  url = "",
  text = "",
  ssid = "",
  password = "",
  security = "WPA",
  phone = "",
  message = "",
}) {
  if (type === "url") return url.trim();
  if (type === "text") return text;
  if (type === "wifi") {
    if (!ssid.trim() || (security !== "nopass" && !password)) return "";
    const encryptedPassword = security === "nopass" ? "" : escapeWifiValue(password);
    return `WIFI:T:${security};S:${escapeWifiValue(ssid)};P:${encryptedPassword};;`;
  }
  if (type === "whatsapp") {
    const digits = phone.replace(/\D/g, "");
    const query = message ? `?text=${encodeURIComponent(message)}` : "";
    return digits ? `https://wa.me/${digits}${query}` : "";
  }
  return "";
}

function channelToLinear(value) {
  const channel = Number.parseInt(value, 16) / 255;
  return channel <= 0.04045
    ? channel / 12.92
    : ((channel + 0.055) / 1.055) ** 2.4;
}

export function relativeLuminance(color) {
  const normalized = color.replace("#", "");
  const hex =
    normalized.length === 3
      ? normalized
          .split("")
          .map((channel) => `${channel}${channel}`)
          .join("")
      : normalized;
  if (!/^[\da-f]{6}$/i.test(hex)) return null;

  const red = channelToLinear(hex.slice(0, 2));
  const green = channelToLinear(hex.slice(2, 4));
  const blue = channelToLinear(hex.slice(4, 6));
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
}

export function contrastRatio(firstColor, secondColor) {
  const first = relativeLuminance(firstColor);
  const second = relativeLuminance(secondColor);
  if (first === null || second === null) return null;
  const lighter = Math.max(first, second);
  const darker = Math.min(first, second);
  return (lighter + 0.05) / (darker + 0.05);
}
