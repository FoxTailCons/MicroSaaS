import { useEffect, useRef, useState } from "react";
import { isSupportedYoutubeUrl } from "./youtubeUrl.js";

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"
).replace(/\/+$/, "");
const POLL_INTERVAL_MS = 1500;
const MAX_WAIT_MS = 30 * 60 * 1000;
const MAX_PLAYLIST_WAIT_MS = 6 * 60 * 60 * 1000 + 5 * 60 * 1000;

function wait(milliseconds, signal) {
  return new Promise((resolve, reject) => {
    const onAbort = () => {
      window.clearTimeout(timer);
      reject(new DOMException("Request aborted", "AbortError"));
    };
    const timer = window.setTimeout(() => {
      signal.removeEventListener("abort", onAbort);
      resolve();
    }, milliseconds);
    signal.addEventListener("abort", onAbort, { once: true });
    if (signal.aborted) onAbort();
  });
}

function apiError(response, fallback) {
  if (response.status === 429) {
    return "O limite temporário foi atingido. Aguarde alguns minutos e tente novamente.";
  }
  if (response.status === 404) {
    return "O servidor reiniciou e perdeu o arquivo temporário. Inicie outro download.";
  }
  return fallback;
}

export default function App() {
  const [url, setUrl] = useState("");
  const [urlError, setUrlError] = useState("");
  const [job, setJob] = useState(null);
  const [busy, setBusy] = useState(false);
  const controllerRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => () => controllerRef.current?.abort(), []);

  async function submit(event) {
    event.preventDefault();
    const form = event.currentTarget;
    if (!form.reportValidity()) return;

    const cleanUrl = url.trim();
    if (!isSupportedYoutubeUrl(cleanUrl)) {
      setUrlError("Use um link HTTPS de vídeo ou playlist pública do YouTube.");
      inputRef.current?.focus();
      return;
    }

    const isPlaylist = new URL(cleanUrl).pathname === "/playlist";
    setUrlError("");
    setBusy(true);
    setJob({ status: "queued", message: "Conectando ao servidor." });
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;

    try {
      const endpoint = isPlaylist ? "playlists" : "downloads";
      const response = await fetch(`${API_BASE_URL}/api/${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: cleanUrl }),
        signal: controller.signal,
      });
      if (!response.ok) {
        throw new Error(
          apiError(response, "Não foi possível iniciar. Confira o link e tente novamente."),
        );
      }

      const { id } = await response.json();
      const deadline =
        Date.now() + (isPlaylist ? MAX_PLAYLIST_WAIT_MS : MAX_WAIT_MS);

      while (Date.now() < deadline) {
        await wait(POLL_INTERVAL_MS, controller.signal);
        const statusResponse = await fetch(
          `${API_BASE_URL}/api/downloads/${encodeURIComponent(id)}`,
          { signal: controller.signal },
        );
        if (!statusResponse.ok) {
          throw new Error(
            apiError(statusResponse, "Não foi possível consultar o download."),
          );
        }

        const nextJob = await statusResponse.json();
        const displayedJob =
          nextJob.kind === "playlist"
            ? {
                ...nextJob,
                items: nextJob.items.map((item) => ({
                  ...item,
                  fileUrl: item.file_url
                    ? new URL(item.file_url, API_BASE_URL).href
                    : null,
                })),
              }
            : nextJob;
        setJob(displayedJob);
        if (nextJob.status === "completed") {
          if (nextJob.kind !== "playlist") {
            setJob({
              ...displayedJob,
              fileUrl: `${API_BASE_URL}/api/downloads/${encodeURIComponent(id)}/file`,
            });
          }
          return;
        }
        if (nextJob.status === "failed") return;
      }

      setJob({
        status: "failed",
        message: isPlaylist
          ? "O tempo de espera acabou. Tente novamente com uma playlist menor."
          : "O tempo de espera acabou. Tente novamente com um vídeo menor.",
      });
    } catch (error) {
      if (error.name !== "AbortError") {
        setJob({
          status: "failed",
          message:
            error instanceof TypeError
              ? "Não foi possível conectar à API. Verifique a configuração do servidor."
              : error.message,
        });
      }
    } finally {
      setBusy(false);
    }
  }

  const progress = Number.isFinite(job?.progress) ? job.progress : undefined;

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main">
        Ir para o conteúdo
      </a>

      <header className="topbar">
        <a className="wordmark" href="./" aria-label="Baixador de MP3, início">
          <span className="wordmark-mark" aria-hidden="true">
            mp3
          </span>
          <span>Baixador de MP3</span>
        </a>
        <p className="topbar-note">Áudio para ouvir offline</p>
      </header>

      <main id="main">
        <section
          className={
            job?.kind === "playlist" && job.items?.length > 0
              ? "workspace workspace--playlist"
              : "workspace"
          }
          aria-labelledby={
            job?.kind === "playlist" && job.items?.length > 0
              ? "playlist-results-title"
              : "page-title"
          }
        >
          <div className="workspace-copy">
            <h1 id="page-title">Do YouTube ao MP3, faixa a faixa.</h1>
            <p className="lead">
              Converta um vídeo ou playlist pública do YouTube em MP3, sem instalar nada.
            </p>
          </div>

          <div className="workspace-panel">
            <form
              className="download-form"
              aria-labelledby="page-title"
              onSubmit={submit}
            >
              <label htmlFor="youtube-url">Link do YouTube</label>
              <p className="field-help" id="url-help">
                Vídeos, Shorts e playlists públicas. Faixas processadas em sequência.
              </p>
              <div className="form-row">
                <input
                  ref={inputRef}
                  id="youtube-url"
                  name="youtube-url"
                  type="url"
                  inputMode="url"
                  autoCapitalize="none"
                  autoCorrect="off"
                  spellCheck="false"
                  placeholder="https://www.youtube.com/watch?v=…"
                  value={url}
                  disabled={busy}
                  onChange={(event) => {
                    setUrl(event.target.value);
                    setUrlError("");
                    setJob(null);
                  }}
                  aria-invalid={urlError ? "true" : "false"}
                  aria-describedby={urlError ? "url-help url-error" : "url-help"}
                  required
                />
                <button className="primary-button" type="submit" disabled={busy}>
                  {busy ? "Processando…" : "Baixar MP3"}
                </button>
              </div>
              {urlError && (
                <p className="field-error" id="url-error">
                  {urlError}
                </p>
              )}
            </form>

            {busy && (
              <div className="job-status" aria-busy="true">
                <progress
                  aria-label="Progresso do download"
                  max="100"
                  value={progress}
                />
                <p className="status-message" role="status" aria-live="polite">
                  {job?.message || "Aguardando o servidor."}
                </p>
              </div>
            )}

            {!busy && job?.status === "completed" && job.kind !== "playlist" && (
              <div className="result" role="status" aria-live="polite">
                <p>{job.message}</p>
                <a className="download-link" href={job.fileUrl}>
                  Salvar arquivo MP3
                </a>
              </div>
            )}

            {!busy && job?.status === "failed" && (
              <p className="status-error" role="alert">
                {job.message}
              </p>
            )}

            {job?.kind === "playlist" && job.items?.length > 0 && (
              <section
                className="playlist-results"
                aria-labelledby="playlist-results-title"
              >
                <h2 id="playlist-results-title">Faixas da playlist</h2>
                {!busy && (
                  <p className="playlist-summary" role="status" aria-live="polite">
                    {job.message}
                  </p>
                )}
                <ol tabIndex={0} aria-labelledby="playlist-results-title">
                  {job.items.map((item) => (
                    <li key={item.index}>
                      <div className="playlist-track-copy">
                        <p className="playlist-track-title">{item.title}</p>
                        <p className="playlist-track-status">{item.message}</p>
                      </div>
                      {item.fileUrl && (
                        <a
                          className="download-link track-download-link"
                          href={item.fileUrl}
                        >
                          Baixar faixa {item.index}
                        </a>
                      )}
                    </li>
                  ))}
                </ol>
              </section>
            )}
          </div>

          <dl className="download-details">
            <div>
              <dt>Formato</dt>
              <dd>MP3 · 192 kb/s</dd>
            </div>
            <div>
              <dt>Limite</dt>
              <dd>Vídeo: 2 h · playlist: 120 faixas/10 h · processamento: até 6 h</dd>
            </div>
            <div>
              <dt>Arquivo</dt>
              <dd>Temporário · 30 min</dd>
            </div>
          </dl>
        </section>

        <aside className="usage-note">
          <p>
            Baixe apenas conteúdo autorizado. Sem cookies ou acesso a conteúdo privado.
          </p>
        </aside>
      </main>

      <footer className="footer">
        <p>Downloads temporários. Nada fica salvo permanentemente.</p>
      </footer>
    </div>
  );
}
