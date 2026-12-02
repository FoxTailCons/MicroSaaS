const QUESTIONS = [
  {
    question: "Por que um QR Code estático não expira?",
    answer:
      "O conteúdo é codificado diretamente na imagem do QR Code. Ele não depende de uma assinatura ou de um serviço intermediário; continuará válido enquanto o conteúdo codificado estiver disponível.",
  },
  {
    question: "Como funcionam os links curtos e a contagem de cliques?",
    answer:
      "O serviço de encurtamento associa um apelido ao endereço original e redireciona quem acessa o link curto. Os cliques são contabilizados pelo backend e podem levar alguns instantes para aparecer nas estatísticas.",
  },
  {
    question: "Como melhorar a leitura do QR Code?",
    answer:
      "Prefira pontos escuros sobre um fundo claro, mantenha contraste forte e deixe uma margem livre em volta do código. Teste a imagem com a câmera de mais de um aparelho antes de imprimir ou compartilhar.",
  },
];

export default function SeoFaqSection() {
  return (
    <section className="faq-section" aria-labelledby="faq-title">
      <p className="eyebrow">Dúvidas frequentes</p>
      <h2 id="faq-title">Perguntas e respostas</h2>
      <div className="faq-list">
        {QUESTIONS.map(({ question, answer }) => (
          <details className="faq-item" key={question}>
            <summary>{question}</summary>
            <p>{answer}</p>
          </details>
        ))}
      </div>
    </section>
  );
}
