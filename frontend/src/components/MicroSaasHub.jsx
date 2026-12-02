import { useState } from "react";
import {
  MICRO_SAAS_IDEAS,
  runIdeaTest,
} from "../services/microSaasIdeas.js";

export default function MicroSaasHub() {
  const [selectedIdea, setSelectedIdea] = useState(null);
  const [testResult, setTestResult] = useState(null);

  function testIdea(idea) {
    setSelectedIdea(idea);
    setTestResult(runIdeaTest(idea.id));
  }

  function repeatTest() {
    if (!selectedIdea) {
      return;
    }

    setTestResult(runIdeaTest(selectedIdea.id));
  }

  return (
    <section className="micro-saas-hub" aria-labelledby="ideas-title">
      <div className="page-intro">
        <p className="eyebrow">Ideias para explorar</p>
        <h1 id="ideas-title">Hub de Micro-SaaS</h1>
        <p className="lead">
          Escolha uma proposta no menu lateral para abrir sua demonstração
          interativa.
        </p>
      </div>

      <div className="ideas-layout">
        <aside className="ideas-sidebar">
          <h2>Novas propostas</h2>
          <nav aria-label="Propostas Micro-SaaS" className="ideas-menu">
            {MICRO_SAAS_IDEAS.map((idea, index) => (
              <button
                aria-pressed={selectedIdea?.id === idea.id}
                className={
                  selectedIdea?.id === idea.id
                    ? "idea-menu-item idea-menu-item--active"
                    : "idea-menu-item"
                }
                key={idea.id}
                onClick={() => testIdea(idea)}
                type="button"
              >
                <span className="idea-menu-index">{index + 1}</span>
                <span>{idea.label}</span>
              </button>
            ))}
          </nav>
        </aside>

        <div className="ideas-content" aria-live="polite">
          {selectedIdea ? (
            <>
              <article className="panel-card idea-details">
                <p className="eyebrow">Proposta {MICRO_SAAS_IDEAS.indexOf(selectedIdea) + 1}</p>
                <h2>{selectedIdea.title}</h2>
                <dl>
                  <div>
                    <dt>O que resolve</dt>
                    <dd>{selectedIdea.problem}</dd>
                  </div>
                  <div>
                    <dt>Proposta de valor</dt>
                    <dd>{selectedIdea.value}</dd>
                  </div>
                  <div>
                    <dt>Monetização</dt>
                    <dd>{selectedIdea.monetization}</dd>
                  </div>
                </dl>
              </article>

              <section className="panel-card idea-test" aria-labelledby="idea-test-title">
                <div className="panel-heading">
                  <div>
                    <p className="eyebrow">Protótipo local</p>
                    <h2 id="idea-test-title">Teste demonstrativo</h2>
                  </div>
                  <button
                    className="primary-button"
                    onClick={repeatTest}
                    type="button"
                  >
                    Testar novamente
                  </button>
                </div>
                {testResult && (
                  <div className="idea-test-result" role="status">
                    <h3>{testResult.title}</h3>
                    <p>{testResult.detail}</p>
                  </div>
                )}
                <p className="field-help">
                  Demonstração somente no navegador: não chama a API, não envia
                  mensagens e não salva dados.
                </p>
              </section>
            </>
          ) : (
            <div className="panel-card ideas-empty">
              <h2>Selecione uma proposta</h2>
              <p>
                Cada item do menu executa uma demonstração local da ideia
                escolhida.
              </p>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
