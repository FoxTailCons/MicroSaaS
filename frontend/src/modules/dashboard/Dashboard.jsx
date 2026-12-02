import { Link } from "react-router-dom"

const products = [
  {
    title: "Agendamento + confirmação via WhatsApp",
    path: "/bookings",
    problem:
      "Barbearias, clínicas, estúdios, lava-rápidos e oficinas perdem receita quando clientes esquecem os horários.",
    value:
      "Link de agendamento simples e lembretes 24h e 2h antes, com opções para confirmar ou reagendar.",
    monetization:
      "Assinatura mensal estimada entre R$ 39 e R$ 99 por profissional ou estabelecimento.",
  },
  {
    title: "Orçamentos e propostas em PDF",
    path: "/proposals",
    problem:
      "Freelancers e pequenas agências ainda montam orçamentos manualmente e recebem aprovações em mensagens dispersas.",
    value:
      "Criação rápida de propostas com itens, parcelas e validade, além de aprovação por link com registro de data, hora e observações.",
    monetization:
      "Freemium com até 5 propostas por mês e plano Pro para propostas ilimitadas, logotipo próprio e PDFs sem marca d'água.",
  },
  {
    title: "Monitor de preços e disponibilidade",
    path: "/price-monitor",
    problem:
      "Lojistas e compradores precisam conferir manualmente muitas páginas para acompanhar preços e estoque.",
    value:
      "Monitore URLs e receba alertas quando um preço mudar, um produto entrar em promoção ou voltar ao estoque.",
    monetization:
      "Planos por quantidade de URLs e frequência de atualização, como checagens diárias ou a cada 2 horas.",
  },
  {
    title: "Link na bio focado em conversão",
    path: "/bio-links",
    problem:
      "Criadores e pequenos negócios precisam reunir ofertas e canais de contato em uma página mais útil que uma lista genérica de links.",
    value:
      "Página personalizável com temas, botões de WhatsApp, PIX copia-e-cola, ofertas, FAQ e métricas de cliques.",
    monetization:
      "Plano gratuito básico e plano pago com domínio próprio, remoção da marca e métricas detalhadas.",
  },
  {
    title: "Depoimentos e prova social",
    path: "/testimonials",
    problem:
      "Pequenas empresas deixam de coletar avaliações e têm dificuldade para organizar depoimentos de clientes.",
    value:
      "Link com três perguntas rápidas que organiza as respostas e gera um widget ou bloco HTML/React para sites e landing pages.",
    monetization:
      "Plano gratuito limitado e upgrade para formulários personalizados e múltiplos projetos.",
  },
  {
    title: "Organizador de planilhas e extratos",
    path: "/sheet-cleaner",
    problem:
      "Pequenos negócios precisam padronizar planilhas, organizar lançamentos e preparar relatórios para contabilidade ou gestão.",
    value:
      "Importação de CSV, XLSX ou OFX, mapeamento de colunas com regras salvas e exportação dos dados organizados.",
    monetization:
      "Assinatura mensal ou pacotes de processamento para escritórios e pequenas e médias empresas.",
  },
  {
    title: "Página de status e avisos",
    path: "/status-page",
    problem:
      "Empresas de software, provedores e equipes operacionais precisam comunicar interrupções sem depender de redes sociais.",
    value:
      "Página pública leve com histórico de incidentes e avisos de operação normal, instabilidade ou manutenção.",
    monetization:
      "Plano gratuito com uma página e alertas básicos; planos pagos com equipe, domínio e notificações.",
  },
  {
    title: "Contratos e termos simples",
    path: "/contracts",
    problem:
      "Autônomos e pequenos negócios precisam de documentos-base sem começar cada contrato do zero.",
    value:
      "Questionário guiado para preencher documentos como contratos de serviço, locação e termos básicos, com opção de editar e baixar.",
    monetization:
      "Pagamento por documento ou assinatura mensal para quem cria contratos com frequência.",
  },
]

function Dashboard() {
  return (
    <section>
      <div className="mb-8">
        <p className="mb-2 text-sm font-semibold uppercase tracking-wide text-blue-700">
          Micro-SaaS Hub
        </p>
        <h1 className="mb-3 text-3xl font-bold tracking-tight text-slate-950">
          Ferramentas para o seu negócio
        </h1>
        <p className="max-w-3xl text-base leading-7 text-slate-600">
          Explore as oito ideias do hub. Cada opção explica o problema que
          resolve, sua proposta de valor e uma possibilidade de monetização.
        </p>
      </div>

      <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
        {products.map((product, index) => (
          <article
            key={product.path}
            className="flex h-full flex-col rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <p className="mb-2 text-sm font-semibold text-blue-700">
              Ferramenta {index + 1}
            </p>
            <h2 className="mb-5 text-xl font-bold leading-snug text-slate-950">
              {product.title}
            </h2>

            <dl className="space-y-4 text-sm leading-6">
              <div>
                <dt className="mb-1 font-semibold text-slate-800">
                  O que resolve
                </dt>
                <dd className="text-slate-600">{product.problem}</dd>
              </div>
              <div>
                <dt className="mb-1 font-semibold text-slate-800">
                  Proposta de valor
                </dt>
                <dd className="text-slate-600">{product.value}</dd>
              </div>
              <div>
                <dt className="mb-1 font-semibold text-slate-800">
                  Monetização
                </dt>
                <dd className="text-slate-600">{product.monetization}</dd>
              </div>
            </dl>

            <Link
              to={product.path}
              className="mt-6 inline-flex min-h-11 items-center justify-center rounded-md bg-blue-600 px-4 py-2 text-sm font-semibold text-white no-underline hover:bg-blue-700 focus-visible:outline-blue-700"
            >
              Abrir ferramenta
            </Link>
          </article>
        ))}
      </div>
    </section>
  )
}

export default Dashboard
