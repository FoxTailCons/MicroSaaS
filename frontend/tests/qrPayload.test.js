import test from "node:test";
import assert from "node:assert/strict";
import { buildQrPayload, contrastRatio } from "../src/services/qrPayload.js";

test("formats Wi-Fi credentials and escapes delimiters", () => {
  assert.equal(
    buildQrPayload({
      type: "wifi",
      ssid: "Office;5G",
      password: "p:a;ss",
      security: "WPA",
    }),
    "WIFI:T:WPA;S:Office\\;5G;P:p\\:a\\;ss;;",
  );
});

test("formats open Wi-Fi and WhatsApp payloads", () => {
  assert.equal(
    buildQrPayload({ type: "wifi", ssid: "Guest", security: "nopass" }),
    "WIFI:T:nopass;S:Guest;P:;;",
  );
  assert.equal(
    buildQrPayload({
      type: "whatsapp",
      phone: "+55 (11) 99999-1234",
      message: "Olá mundo",
    }),
    "https://wa.me/5511999991234?text=Ol%C3%A1%20mundo",
  );
});

test("requires complete Wi-Fi details and computes contrast ratio", () => {
  assert.equal(
    buildQrPayload({ type: "wifi", ssid: "Office", security: "WPA" }),
    "",
  );
  assert.equal(contrastRatio("#000000", "#ffffff"), 21);
  assert.ok(contrastRatio("#ffffff", "#eeeeee") < 1.2);
});
