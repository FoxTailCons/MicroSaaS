import { useEffect, useRef, useState } from "react";
import { Download, Film } from "lucide-react";
import {
  API_URL,
  createVideoConversion,
  getVideoConversionStatus,
} from "../services/api.js";

const MAX_FILE_SIZE = 200 * 1024 * 1024;
const MAX_WAIT_ATTEMPTS = 1210;
const OUTPUT_FORMATS = [
  ["gif", "GIF animado"],
  ["mp4", "MP4"],
  ["webm", "WebM"],
  ["mp3", "MP3 (somente áudio)"],
  ["wav", "WAV (somente áudio)"],
];

const wait = (milliseconds) =>
  new Promise((resolve) => window.setTimeout(resolve, milliseconds));

export default function VideoConverter() {
  const [file, setFile] = useState(null);
  const [outputFormat, setOutputFormat] = useState("gif");
  const [status, setStatus] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const controllerRef = useRef(null);

  useEffect(() => () => controllerRef.current?.abort(), []);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setStatus(null);
    setBusy(true);
    const controller = new AbortController();
    controllerRef.current = controller;

    try {
      const job = await createVideoConversion(file, outputFormat, controller.signal);
      for (let attempt = 0; attempt < MAX_WAIT_ATTEMPTS; attempt += 1) {
        await wait(1500);
        const nextStatus = await getVideoConversionStatus(job.id, controller.signal);
        setStatus(nextStatus);
        if (nextStatus.status === "completed") return;
        if (nextStatus.status === "failed") {
          setError(nextStatus.message);
          return;
        }
      }
      setError("A conversão ainda não terminou. Atualize a página e tente novamente.");
    } catch (requestError) {
      if (requestError.name !== "AbortError") {
        setError(requestError.message);
      }
    } finally {
      if (controllerRef.current === controller) {
        controllerRef.current = null;
        setBusy(false);
      }
    }
  }

  function chooseFile(event) {
    const selectedFile = event.target.files?.[0] || null;
    setFile(selectedFile);
    setStatus(null);
    setError("");
    if (selectedFile && selectedFile.size > MAX_FILE_SIZE) {
      setError("O vídeo ultrapassa o limite de 200 MB.");
      setFile(null);
    }
  }

  return (
    <section className="panel-card video-converter" aria-labelledby="video-converter-title">
      <div className="panel-heading">
        <span className="panel-icon" aria-hidden="true">
          <Film size={20} />
        </span>
        <div>
          <h2 id="video-converter-title">Converta um vídeo</h2>
          <p>Envie um arquivo e escolha o formato de saída.</p>
        </div>
      </div>

      <form className="tool-form" onSubmit={submit}>
        <label htmlFor="video-file">Arquivo de vídeo</label>
        <input
          accept="video/*,.mkv,.mov"
          disabled={busy}
          id="video-file"
          onChange={chooseFile}
          required
          type="file"
        />
        <p className="field-help">
          Até 200 MB e 2 horas de duração. O arquivo fica disponível por 30 minutos.
        </p>

        <label htmlFor="video-output-format">Converter para</label>
        <select
          disabled={busy}
          id="video-output-format"
          onChange={(event) => setOutputFormat(event.target.value)}
          value={outputFormat}
        >
          {OUTPUT_FORMATS.map(([value, label]) => (
            <option key={value} value={value}>{label}</option>
          ))}
        </select>

        <button className="primary-button" disabled={busy || !file} type="submit">
          {busy ? "Convertendo…" : "Converter vídeo"}
        </button>
      </form>

      {busy && (
        <p className="status-message" role="status">
          {status?.message || "Enviando arquivo…"}
        </p>
      )}
      {error && <p className="status-error" role="alert">{error}</p>}
      {status?.status === "completed" && (
        <a
          className="primary-button video-download"
          href={`${API_URL}/api/downloads/${encodeURIComponent(status.id)}/file`}
        >
          <Download aria-hidden="true" size={18} />
          Baixar {outputFormat.toUpperCase()}
        </a>
      )}
      <p className="field-help video-privacy">
        Os arquivos são processados no servidor e removidos automaticamente após 30 minutos.
      </p>
    </section>
  );
}
