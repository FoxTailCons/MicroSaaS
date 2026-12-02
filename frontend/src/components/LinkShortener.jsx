import { useEffect, useState } from "react";
import {
  ArrowUpRight,
  Check,
  Copy,
  QrCode,
  RefreshCw,
} from "lucide-react";
import { getLinkStats, shortenUrl } from "../services/api.js";

const HISTORY_KEY = "baixador-mp3:recent-links";

function readRecentLinks() {
  const saved = window.localStorage.getItem(HISTORY_KEY);
  if (!saved) return [];
  const parsed = JSON.parse(saved);
  return Array.isArray(parsed) ? parsed.slice(0, 10) : [];
}

export default function LinkShortener({ onGenerateQr }) {
  const [url, setUrl] = useState("");
  const [customSlug, setCustomSlug] = useState("");
  const [websiteHp, setWebsiteHp] = useState("");
  const [result, setResult] = useState(null);
  const [recentLinks, setRecentLinks] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    try {
      setRecentLinks(readRecentLinks());
    } catch {
      setNotice("O histórico não pôde ser lido neste navegador.");
    }
  }, []);

  async function copyLink(shortUrl) {
    try {
      await navigator.clipboard.writeText(shortUrl);
      setCopied(true);
      setNotice("Link copiado!");
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setError("Não foi possível copiar automaticamente. Selecione e copie o link.");
    }
  }

  function saveRecent(nextLinks) {
    const limitedLinks = nextLinks.slice(0, 10);
    setRecentLinks(limitedLinks);
    try {
      window.localStorage.setItem(HISTORY_KEY, JSON.stringify(limitedLinks));
      setNotice("");
    } catch {
      setNotice("Link criado, mas o histórico não pôde ser salvo neste navegador.");
    }
  }

  async function submit(event) {
    event.preventDefault();
    setError("");
    setNotice("");
    setBusy(true);
    try {
      const shortened = await shortenUrl({
        url: url.trim(),
        custom_slug: customSlug.trim() || null,
        website_hp: websiteHp,
      });
      setResult(shortened);
      const nextLink = { ...shortened, saved_at: new Date().toISOString() };
      saveRecent([
        nextLink,
        ...recentLinks.filter((item) => item.slug !== shortened.slug),
      ]);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  async function refreshClicks(slug) {
    setError("");
    setNotice("");
    try {
      const stats = await getLinkStats(slug);
      const nextLinks = recentLinks.map((item) =>
        item.slug === slug ? { ...item, ...stats } : item,
      );
      saveRecent(nextLinks);
      if (result?.slug === slug) setResult((previous) => ({ ...previous, ...stats }));
      setNotice("Cliques atualizados.");
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  return (
    <div className="shortener-layout">
      <section className="panel-card" aria-labelledby="shortener-form-title">
        <div className="panel-heading">
          <span className="panel-icon" aria-hidden="true">
            <ArrowUpRight size={20} />
          </span>
          <div>
            <h2 id="shortener-form-title">Encurte seu link</h2>
            <p>Links curtos para compartilhar com facilidade.</p>
          </div>
        </div>

        <form className="tool-form" onSubmit={submit}>
          <label htmlFor="long-url">URL longa</label>
          <input
            autoCapitalize="none"
            autoCorrect="off"
            id="long-url"
            inputMode="url"
            name="url"
            onChange={(event) => setUrl(event.target.value)}
            placeholder="https://exemplo.com/sua-pagina"
            required
            type="url"
            value={url}
          />

          <label htmlFor="custom-slug">Apelido personalizado (opcional)</label>
          <input
            autoCapitalize="none"
            autoCorrect="off"
            id="custom-slug"
            maxLength={25}
            minLength={3}
            name="custom_slug"
            onChange={(event) => setCustomSlug(event.target.value)}
            placeholder="meu-link"
            value={customSlug}
          />
          <p className="field-help">De 3 a 25 caracteres. O servidor valida o apelido.</p>

          <input
            aria-hidden="true"
            autoComplete="off"
            className="hidden"
            name="website_hp"
            onChange={(event) => setWebsiteHp(event.target.value)}
            tabIndex={-1}
            value={websiteHp}
          />

          <button className="primary-button" disabled={busy} type="submit">
            {busy ? "Criando link…" : "Encurtar link"}
          </button>
        </form>

        {error && <p className="status-error" role="alert">{error}</p>}
        {notice && <p className="status-message" role="status">{notice}</p>}

        {result && (
          <article className="short-link-result" aria-live="polite">
            <div className="result-heading">
              <Check aria-hidden="true" size={18} />
              <h3>Seu link está pronto</h3>
            </div>
            <a className="short-url" href={result.short_url} rel="noreferrer" target="_blank">
              {result.short_url}
            </a>
            <p className="original-url">
              <span>Original</span>
              <a href={result.original_url} rel="noreferrer" target="_blank">
                {result.original_url}
              </a>
            </p>
            <p className="click-count">Cliques: {result.clicks}</p>
            <div className="result-actions">
              <button className="secondary-button" onClick={() => copyLink(result.short_url)} type="button">
                <Copy aria-hidden="true" size={16} />
                {copied ? "Copiado!" : "Copiar"}
              </button>
              <button
                className="secondary-button"
                onClick={() => onGenerateQr(result.short_url)}
                type="button"
              >
                <QrCode aria-hidden="true" size={16} />
                Gerar QR Code deste Link
              </button>
            </div>
          </article>
        )}
      </section>

      <section className="panel-card history-card" aria-labelledby="recent-links-title">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">Neste dispositivo</p>
            <h2 id="recent-links-title">Links recentes</h2>
          </div>
          <span className="history-limit">Até 10</span>
        </div>
        {recentLinks.length === 0 ? (
          <p className="empty-state">Seus links criados aparecerão aqui.</p>
        ) : (
          <ul className="history-list">
            {recentLinks.map((item) => (
              <li key={item.slug}>
                <div className="history-link-copy">
                  <a href={item.short_url} rel="noreferrer" target="_blank">
                    {item.short_url}
                  </a>
                  <span>{item.clicks} cliques</span>
                </div>
                <div className="history-actions">
                  <button
                    aria-label={`Copiar ${item.short_url}`}
                    className="icon-button"
                    onClick={() => copyLink(item.short_url)}
                    title="Copiar link"
                    type="button"
                  >
                    <Copy aria-hidden="true" size={16} />
                  </button>
                  <button
                    aria-label={`Abrir QR Code para ${item.short_url}`}
                    className="icon-button"
                    onClick={() => onGenerateQr(item.short_url)}
                    title="Abrir QR Code"
                    type="button"
                  >
                    <QrCode aria-hidden="true" size={16} />
                  </button>
                  <button
                    aria-label={`Atualizar cliques de ${item.short_url}`}
                    className="icon-button"
                    onClick={() => refreshClicks(item.slug)}
                    title="Atualizar cliques"
                    type="button"
                  >
                    <RefreshCw aria-hidden="true" size={16} />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
