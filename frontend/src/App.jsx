import { useEffect, useState } from "react";
import { Download, Film, Lightbulb, Link2, Moon, QrCode, Sun } from "lucide-react";
import LinkShortener from "./components/LinkShortener.jsx";
import MicroSaasHub from "./components/MicroSaasHub.jsx";
import QrCodeGenerator from "./components/QrCodeGenerator.jsx";
import SeoFaqSection from "./components/SeoFaqSection.jsx";
import VideoConverter from "./components/VideoConverter.jsx";
import { API_URL } from "./services/api.js";

const windowsDownloadUrl =
  import.meta.env.VITE_WINDOWS_DOWNLOAD_URL ||
  "https://media.githubusercontent.com/media/FoxTailCons/MicroSaaS/main/backend/installers/BaixadorMP3-Setup.exe";
const androidDownloadUrl =
  import.meta.env.VITE_ANDROID_DOWNLOAD_URL ||
  "https://media.githubusercontent.com/media/FoxTailCons/MicroSaaS/main/backend/installers/BaixadorMP3.apk";
const DOWNLOADS = [
  {
    id: "windows",
    label: "Windows",
    title: "Aplicativo para Windows",
    description: "Instalador desktop EXE · 104 MB.",
    url: windowsDownloadUrl,
  },
  {
    id: "android",
    label: "Android",
    title: "Aplicativo para Android",
    description: "APK de teste (build debug) · 89 MB.",
    url: androidDownloadUrl,
  },
];

const TABS = [
  { id: "downloads", label: "Downloads", icon: Download },
  { id: "shortener", label: "Encurtador de link", icon: Link2 },
  { id: "qr", label: "Gerador de QR Code", icon: QrCode },
  { id: "video", label: "Conversor de vídeo", icon: Film },
  { id: "ideas", label: "Ideias SaaS", icon: Lightbulb },
];

export default function App() {
  const [activeTab, setActiveTab] = useState("downloads");
  const [qrInitialValue, setQrInitialValue] = useState("");
  const [theme, setTheme] = useState(() => {
    const savedTheme = window.localStorage.getItem("baixador-theme");
    if (savedTheme === "light" || savedTheme === "dark") {
      return savedTheme;
    }
    return window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  });

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    window.localStorage.setItem("baixador-theme", theme);
  }, [theme]);

  function openQrCode(value) {
    setQrInitialValue(value);
    setActiveTab("qr");
  }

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
        <nav className="app-nav" aria-label="Ferramentas">
          {TABS.map(({ id, label, icon: Icon }) => (
            <button
              aria-current={activeTab === id ? "page" : undefined}
              className={activeTab === id ? "nav-button nav-button--active" : "nav-button"}
              key={id}
              onClick={() => setActiveTab(id)}
              type="button"
            >
              <Icon aria-hidden="true" size={17} />
              <span>{label}</span>
            </button>
          ))}
        </nav>
        <button
          aria-label={theme === "dark" ? "Ativar tema claro" : "Ativar tema escuro"}
          aria-pressed={theme === "dark"}
          className="theme-toggle"
          onClick={() => setTheme((current) => (current === "dark" ? "light" : "dark"))}
          type="button"
        >
          {theme === "dark" ? (
            <Sun aria-hidden="true" size={18} />
          ) : (
            <Moon aria-hidden="true" size={18} />
          )}
          <span>{theme === "dark" ? "Tema claro" : "Tema escuro"}</span>
        </button>
      </header>

      <main className="tools-main" id="main">
        {activeTab === "downloads" && (
          <section aria-labelledby="page-title" className="downloads-page">
            <div className="page-intro">
              <p className="eyebrow">Aplicativos e ferramentas gratuitas</p>
              <h1 id="page-title">Baixe o app ou crie links e QR Codes.</h1>
              <p className="lead">
                Escolha seu aplicativo ou use as ferramentas online, sem cadastro.
              </p>
              <div aria-label="Benefícios" className="trust-badges">
                <span>100% Grátis</span>
                <span>Sem Cadastro</span>
                <span>QR Codes estáticos e permanentes</span>
              </div>
            </div>

            <section aria-labelledby="downloads-title" className="downloads-section">
              <div className="section-heading">
                <div>
                  <p className="eyebrow">Instale no seu dispositivo</p>
                  <h2 id="downloads-title">Downloads</h2>
                </div>
                <p>Os instaladores são distribuídos pelas releases oficiais do projeto.</p>
              </div>
              <div className="download-cards">
                {DOWNLOADS.map((item) => (
                  <article className="download-card" key={item.id}>
                    <span className="platform-tag">{item.label}</span>
                    <h3>{item.title}</h3>
                    <p>{item.description}</p>
                    <a
                      className="primary-button"
                      href={item.url}
                    >
                      <Download aria-hidden="true" size={18} />
                      Baixar {item.id === "windows" ? "EXE" : "APK"}
                    </a>
                  </article>
                ))}
              </div>
            </section>

            <section aria-labelledby="tools-title" className="quick-tools">
              <div className="section-heading">
                <div>
                  <p className="eyebrow">Sem instalar nada</p>
                  <h2 id="tools-title">Ferramentas de links</h2>
                </div>
              </div>
              <div className="tool-cards">
                <button
                  className="tool-card"
                  onClick={() => setActiveTab("video")}
                  type="button"
                >
                  <Film aria-hidden="true" size={21} />
                  <span>
                    <strong>Conversor de vídeo</strong>
                    <small>Converta vídeos para GIF, MP4, WebM ou áudio.</small>
                  </span>
                </button>
                <button
                  className="tool-card"
                  onClick={() => setActiveTab("shortener")}
                  type="button"
                >
                  <Link2 aria-hidden="true" size={21} />
                  <span>
                    <strong>Encurtador de Link</strong>
                    <small>Crie links curtos e acompanhe cliques.</small>
                  </span>
                </button>
                <button
                  className="tool-card"
                  onClick={() => setActiveTab("qr")}
                  type="button"
                >
                  <QrCode aria-hidden="true" size={21} />
                  <span>
                    <strong>Gerador de QR Code</strong>
                    <small>Crie QR Codes estáticos que não expiram.</small>
                  </span>
                </button>
              </div>
            </section>
          </section>
        )}

        {activeTab === "shortener" && (
          <section className="tool-page" aria-labelledby="shortener-title">
            <div className="page-intro">
              <p className="eyebrow">Grátis · sem cadastro</p>
              <h1 id="shortener-title">Encurtador de Link</h1>
              <p className="lead">Crie um link curto e consulte os cliques quando quiser.</p>
            </div>
            <LinkShortener onGenerateQr={openQrCode} />
            <SeoFaqSection />
          </section>
        )}

        {activeTab === "qr" && (
          <section className="tool-page" aria-labelledby="qr-title">
            <div className="page-intro">
              <p className="eyebrow">Grátis · gerado no seu dispositivo</p>
              <h1 id="qr-title">Gerador de QR Code (Não Expira)</h1>
              <p className="lead">
                Personalize e baixe um QR Code estático. Seus dados não são enviados
                para o servidor.
              </p>
            </div>
            <QrCodeGenerator initialValue={qrInitialValue} />
            <SeoFaqSection />
          </section>
        )}

        {activeTab === "video" && (
          <section className="tool-page" aria-labelledby="video-title">
            <div className="page-intro">
              <p className="eyebrow">Grátis · arquivos removidos em 30 minutos</p>
              <h1 id="video-title">Conversor de vídeo</h1>
              <p className="lead">
                Transforme um vídeo em GIF, MP4, WebM, MP3 ou WAV.
              </p>
            </div>
            <VideoConverter />
          </section>
        )}

        {activeTab === "ideas" && <MicroSaasHub />}
      </main>

      <footer className="footer">
        <p>QR Codes estáticos: permanentes e sem expiração.</p>
      </footer>
    </div>
  );
}
