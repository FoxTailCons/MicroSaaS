import { useEffect, useMemo, useRef, useState } from "react";
import QRCodeStyling from "qr-code-styling";
import { Download, ImagePlus } from "lucide-react";
import { buildQrPayload, contrastRatio } from "../services/qrPayload.js";

const DOT_STYLES = [
  ["dots", "Pontos"],
  ["rounded", "Arredondado"],
  ["square", "Quadrado"],
  ["classy", "Clássico"],
  ["classy-rounded", "Clássico arredondado"],
  ["extra-rounded", "Extra arredondado"],
];
const CORNER_STYLES = [
  ["square", "Quadrado"],
  ["extra-rounded", "Arredondado"],
  ["dot", "Ponto"],
];

export default function QrCodeGenerator({ initialValue = "" }) {
  const [type, setType] = useState("url");
  const [url, setUrl] = useState("");
  const [text, setText] = useState("");
  const [ssid, setSsid] = useState("");
  const [password, setPassword] = useState("");
  const [security, setSecurity] = useState("WPA");
  const [phone, setPhone] = useState("");
  const [message, setMessage] = useState("");
  const [dotColor, setDotColor] = useState("#173f3b");
  const [gradientMode, setGradientMode] = useState(false);
  const [gradientType, setGradientType] = useState("linear");
  const [gradientStart, setGradientStart] = useState("#174b45");
  const [gradientEnd, setGradientEnd] = useState("#55a58d");
  const [gradientAngle, setGradientAngle] = useState(45);
  const [backgroundColor, setBackgroundColor] = useState("#ffffff");
  const [transparentBackground, setTransparentBackground] = useState(false);
  const [dotStyle, setDotStyle] = useState("rounded");
  const [cornerStyle, setCornerStyle] = useState("extra-rounded");
  const [cornerColor, setCornerColor] = useState("#173f3b");
  const [correctionLevel, setCorrectionLevel] = useState("Q");
  const [logoDataUrl, setLogoDataUrl] = useState("");
  const [logoSize, setLogoSize] = useState(0.18);
  const [hideBackgroundDots, setHideBackgroundDots] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const qrHostRef = useRef(null);
  const qrCodeRef = useRef(null);

  useEffect(() => {
    if (initialValue) {
      setType("url");
      setUrl(initialValue);
    }
  }, [initialValue]);

  const payload = useMemo(
    () =>
      buildQrPayload({
        type,
        url,
        text,
        ssid,
        password,
        security,
        phone,
        message,
      }),
    [type, url, text, ssid, password, security, phone, message],
  );

  const qrOptions = useMemo(
    () => ({
      width: 320,
      height: 320,
      type: "canvas",
      data: payload || " ",
      image: logoDataUrl || undefined,
      margin: 12,
      qrOptions: {
        errorCorrectionLevel: logoDataUrl ? "H" : correctionLevel,
      },
      imageOptions: {
        crossOrigin: "anonymous",
        margin: 6,
        imageSize: logoSize,
        hideBackgroundDots,
      },
      dotsOptions: gradientMode
        ? {
            type: dotStyle,
            gradient: {
              type: gradientType,
              rotation: (gradientAngle * Math.PI) / 180,
              colorStops: [
                { offset: 0, color: gradientStart },
                { offset: 1, color: gradientEnd },
              ],
            },
          }
        : { type: dotStyle, color: dotColor },
      cornersSquareOptions: { type: cornerStyle, color: cornerColor },
      cornersDotOptions: { type: cornerStyle, color: cornerColor },
      backgroundOptions: {
        color: transparentBackground ? "transparent" : backgroundColor,
      },
    }),
    [
      payload,
      logoDataUrl,
      logoSize,
      hideBackgroundDots,
      correctionLevel,
      gradientMode,
      dotStyle,
      gradientType,
      gradientAngle,
      gradientStart,
      gradientEnd,
      dotColor,
      cornerStyle,
      cornerColor,
      transparentBackground,
      backgroundColor,
    ],
  );

  useEffect(() => {
    const qrCode = new QRCodeStyling(qrOptions);
    qrCodeRef.current = qrCode;
    if (qrHostRef.current) qrCode.append(qrHostRef.current);
    return () => {
      qrCodeRef.current = null;
      qrHostRef.current?.replaceChildren();
    };
  }, []);

  useEffect(() => {
    qrCodeRef.current?.update(qrOptions);
  }, [qrOptions]);

  const contrastColors = gradientMode
    ? [gradientStart, gradientEnd]
    : [dotColor];
  const contrastValues = transparentBackground
    ? []
    : contrastColors
        .map((color) => contrastRatio(color, backgroundColor))
        .filter((value) => value !== null);
  const lowContrast =
    contrastValues.length > 0 && Math.min(...contrastValues) < 4.5;

  function handleLogoChange(event) {
    const file = event.target.files?.[0];
    setError("");
    setNotice("");
    if (!file) {
      setLogoDataUrl("");
      return;
    }
    if (!file.type.startsWith("image/")) {
      setError("Selecione um arquivo de imagem.");
      event.target.value = "";
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setError("A imagem do logotipo deve ter no máximo 5 MB.");
      event.target.value = "";
      return;
    }

    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === "string") setLogoDataUrl(reader.result);
    };
    reader.onerror = () => setError("Não foi possível ler a imagem selecionada.");
    reader.readAsDataURL(file);
  }

  async function downloadQr(extension) {
    if (!payload) {
      setError("Preencha os dados para gerar o QR Code antes de baixar.");
      return;
    }
    setError("");
    setNotice("");
    try {
      await qrCodeRef.current?.download({
        name: "qr-code-estatico",
        extension,
      });
      setNotice(`Download ${extension.toUpperCase()} iniciado.`);
    } catch {
      setError(`Não foi possível exportar o arquivo ${extension.toUpperCase()}.`);
    }
  }

  return (
    <div className="qr-layout">
      <section className="panel-card qr-controls" aria-labelledby="qr-controls-title">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">Personalize seu código</p>
            <h2 id="qr-controls-title">Conteúdo e aparência</h2>
          </div>
        </div>

        <label htmlFor="qr-content-type">Tipo de conteúdo</label>
        <select
          id="qr-content-type"
          onChange={(event) => setType(event.target.value)}
          value={type}
        >
          <option value="url">Link (URL)</option>
          <option value="text">Texto Livre</option>
          <option value="wifi">Wi-Fi</option>
          <option value="whatsapp">WhatsApp</option>
        </select>

        {type === "url" && (
          <label className="field-stack" htmlFor="qr-url">
            Link (URL)
            <input
              autoCapitalize="none"
              id="qr-url"
              onChange={(event) => setUrl(event.target.value)}
              placeholder="https://exemplo.com"
              type="url"
              value={url}
            />
          </label>
        )}
        {type === "text" && (
          <label className="field-stack" htmlFor="qr-text">
            Texto livre
            <textarea
              id="qr-text"
              onChange={(event) => setText(event.target.value)}
              placeholder="Digite o texto para incluir no QR Code"
              rows={4}
              value={text}
            />
          </label>
        )}
        {type === "wifi" && (
          <div className="field-grid">
            <label className="field-stack" htmlFor="wifi-ssid">
              Nome da rede (SSID)
              <input
                autoComplete="off"
                id="wifi-ssid"
                onChange={(event) => setSsid(event.target.value)}
                value={ssid}
              />
            </label>
            <label className="field-stack" htmlFor="wifi-security">
              Segurança
              <select
                id="wifi-security"
                onChange={(event) => setSecurity(event.target.value)}
                value={security}
              >
                <option value="WPA">WPA/WPA2</option>
                <option value="WEP">WEP</option>
                <option value="nopass">Sem senha</option>
              </select>
            </label>
            {security !== "nopass" && (
              <label className="field-stack" htmlFor="wifi-password">
                Senha
                <input
                  autoComplete="off"
                  id="wifi-password"
                  onChange={(event) => setPassword(event.target.value)}
                  type="password"
                  value={password}
                />
              </label>
            )}
          </div>
        )}
        {type === "whatsapp" && (
          <div className="field-grid">
            <label className="field-stack" htmlFor="whatsapp-phone">
              Número com código do país
              <input
                autoComplete="tel"
                id="whatsapp-phone"
                inputMode="tel"
                onChange={(event) => setPhone(event.target.value)}
                placeholder="+55 11 99999-9999"
                value={phone}
              />
            </label>
            <label className="field-stack" htmlFor="whatsapp-message">
              Mensagem (opcional)
              <textarea
                id="whatsapp-message"
                onChange={(event) => setMessage(event.target.value)}
                rows={3}
                value={message}
              />
            </label>
          </div>
        )}

        <div className="control-divider" />
        <div className="field-grid">
          <label className="field-stack" htmlFor="dot-style">
            Estilo dos pontos
            <select
              id="dot-style"
              onChange={(event) => setDotStyle(event.target.value)}
              value={dotStyle}
            >
              {DOT_STYLES.map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </label>
          <label className="field-stack" htmlFor="corner-style">
            Estilo dos cantos
            <select
              id="corner-style"
              onChange={(event) => setCornerStyle(event.target.value)}
              value={cornerStyle}
            >
              {CORNER_STYLES.map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </label>
        </div>

        <fieldset className="color-controls">
          <legend>Cor dos pontos</legend>
          <label className="check-row">
            <input
              checked={gradientMode}
              onChange={(event) => setGradientMode(event.target.checked)}
              type="checkbox"
            />
            Usar degradê
          </label>
          {gradientMode ? (
            <div className="field-grid">
              <label className="field-stack" htmlFor="gradient-type">
                Tipo do degradê
                <select
                  id="gradient-type"
                  onChange={(event) => setGradientType(event.target.value)}
                  value={gradientType}
                >
                  <option value="linear">Linear</option>
                  <option value="radial">Radial</option>
                </select>
              </label>
              <label className="field-stack" htmlFor="gradient-start">
                Cor inicial
                <input
                  id="gradient-start"
                  onChange={(event) => setGradientStart(event.target.value)}
                  type="color"
                  value={gradientStart}
                />
              </label>
              <label className="field-stack" htmlFor="gradient-end">
                Cor final
                <input
                  id="gradient-end"
                  onChange={(event) => setGradientEnd(event.target.value)}
                  type="color"
                  value={gradientEnd}
                />
              </label>
              <label className="field-stack" htmlFor="gradient-angle">
                Ângulo: {gradientAngle}°
                <input
                  id="gradient-angle"
                  max="360"
                  min="0"
                  onChange={(event) => setGradientAngle(Number(event.target.value))}
                  type="range"
                  value={gradientAngle}
                />
              </label>
            </div>
          ) : (
            <label className="field-stack" htmlFor="dot-color">
              Cor sólida
              <input
                id="dot-color"
                onChange={(event) => setDotColor(event.target.value)}
                type="color"
                value={dotColor}
              />
            </label>
          )}
        </fieldset>

        <div className="field-grid">
          <label className="field-stack" htmlFor="corner-color">
            Cor dos cantos
            <input
              id="corner-color"
              onChange={(event) => setCornerColor(event.target.value)}
              type="color"
              value={cornerColor}
            />
          </label>
          <label className="field-stack" htmlFor="qr-background">
            Cor de fundo
            <input
              disabled={transparentBackground}
              id="qr-background"
              onChange={(event) => setBackgroundColor(event.target.value)}
              type="color"
              value={backgroundColor}
            />
          </label>
        </div>
        <label className="check-row">
          <input
            checked={transparentBackground}
            onChange={(event) => setTransparentBackground(event.target.checked)}
            type="checkbox"
          />
          Fundo Transparente
        </label>

        <div className="field-grid">
          <label className="field-stack" htmlFor="logo-file">
            <span>Logotipo central (opcional)</span>
            <span className="file-control">
              <ImagePlus aria-hidden="true" size={17} />
              Escolher imagem
            </span>
            <input
              accept="image/*"
              className="visually-hidden"
              id="logo-file"
              onChange={handleLogoChange}
              type="file"
            />
          </label>
          <label className="field-stack" htmlFor="correction-level">
            Correção de erros
            <select
              disabled={Boolean(logoDataUrl)}
              id="correction-level"
              onChange={(event) => setCorrectionLevel(event.target.value)}
              value={logoDataUrl ? "H" : correctionLevel}
            >
              <option value="M">Média (M)</option>
              <option value="Q">Alta (Q)</option>
              {logoDataUrl && <option value="H">Máxima (H)</option>}
            </select>
          </label>
        </div>
        {logoDataUrl && (
          <>
            <label className="field-stack" htmlFor="logo-size">
              Tamanho do logotipo: {Math.round(logoSize * 100)}%
              <input
                id="logo-size"
                max="0.25"
                min="0.1"
                onChange={(event) => setLogoSize(Number(event.target.value))}
                step="0.01"
                type="range"
                value={logoSize}
              />
            </label>
            <label className="check-row">
              <input
                checked={hideBackgroundDots}
                onChange={(event) => setHideBackgroundDots(event.target.checked)}
                type="checkbox"
              />
              Limpar pontos atrás do logotipo
            </label>
          </>
        )}
        {!logoDataUrl && (
          <p className="field-help">Se adicionar um logotipo, a correção de erros será definida como H.</p>
        )}
      </section>

      <aside className="qr-preview-column">
        <section className="panel-card qr-preview-card" aria-label="Pré-visualização do QR Code">
          <div className="qr-preview-surface">
            <div className="qr-preview" ref={qrHostRef} />
          </div>
          {payload ? (
            <p className="payload-preview">{payload}</p>
          ) : (
            <p className="empty-state">Preencha os dados para pré-visualizar seu QR Code.</p>
          )}
          {lowContrast && (
            <p className="contrast-warning" role="status">
              O contraste entre os pontos e o fundo está baixo. Escolha cores mais
              contrastantes para facilitar a leitura por câmeras.
            </p>
          )}
          {error && <p className="status-error" role="alert">{error}</p>}
          {notice && <p className="status-message" role="status">{notice}</p>}
          <div className="export-actions">
            <button
              className="primary-button"
              disabled={!payload}
              onClick={() => downloadQr("png")}
              type="button"
            >
              <Download aria-hidden="true" size={17} />
              Baixar PNG
            </button>
            <button
              className="secondary-button"
              disabled={!payload}
              onClick={() => downloadQr("svg")}
              type="button"
            >
              <Download aria-hidden="true" size={17} />
              Baixar SVG
            </button>
          </div>
        </section>
        <p className="static-qr-badge">
          QR Code estático: permanece válido e nunca expira.
        </p>
      </aside>
    </div>
  );
}
