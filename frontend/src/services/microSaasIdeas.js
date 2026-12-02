export const MICRO_SAAS_IDEAS = [
  {
    id: "bookings",
    label: "Agendamento via WhatsApp",
    title: "Agendamento + confirmação automática via WhatsApp",
    problem:
      "Barbearias, clínicas, estúdios de estética, lava-rápidos e oficinas perdem receita quando clientes esquecem os horários.",
    value:
      "Link de agendamento simples e lembretes 24h e 2h antes, com opções para confirmar ou reagendar.",
    monetization:
      "Assinatura mensal estimada entre R$ 39 e R$ 99 por profissional ou estabelecimento.",
  },
  {
    id: "proposals",
    label: "Propostas em PDF",
    title: "Gerador de orçamentos e propostas em PDF",
    problem:
      "Freelancers e pequenas agências ainda montam orçamentos manualmente e recebem aprovações em mensagens dispersas.",
    value:
      "Criação rápida de propostas com itens, parcelas e validade, além de aprovação por link com registro de data, hora e observações.",
    monetization:
      "Freemium com até 5 propostas por mês e plano Pro para propostas ilimitadas, logotipo próprio e PDFs sem marca d'água.",
  },
  {
    id: "price-monitor",
    label: "Monitor de preços",
    title: "Monitor de preços e disponibilidade",
    problem:
      "Lojistas e compradores precisam conferir manualmente muitas páginas para acompanhar preços e estoque.",
    value:
      "Monitore URLs e receba alertas quando um preço mudar, um produto entrar em promoção ou voltar ao estoque.",
    monetization:
      "Planos por quantidade de URLs e frequência de atualização, como checagens diárias ou a cada 2 horas.",
  },
  {
    id: "bio-links",
    label: "Link na bio",
    title: "Página de link-na-bio focada em conversão",
    problem:
      "Criadores e pequenos negócios precisam reunir ofertas e canais de contato em uma página mais útil que uma lista genérica de links.",
    value:
      "Página personalizável com temas, botões de WhatsApp, PIX copia-e-cola, ofertas, FAQ e métricas de cliques.",
    monetization:
      "Plano gratuito básico e plano pago com domínio próprio, remoção da marca e métricas detalhadas.",
  },
  {
    id: "testimonials",
    label: "Depoimentos",
    title: "Coletor de depoimentos e prova social",
    problem:
      "Pequenas empresas deixam de coletar avaliações e têm dificuldade para organizar depoimentos de clientes.",
    value:
      "Link com três perguntas rápidas que organiza as respostas e gera um widget ou bloco HTML/React para sites e landing pages.",
    monetization:
      "Plano gratuito limitado e upgrade para formulários personalizados e múltiplos projetos.",
  },
  {
    id: "sheet-cleaner",
    label: "Organizador de planilhas",
    title: "Conversor e organizador de planilhas e extratos",
    problem:
      "Pequenos negócios precisam padronizar planilhas, organizar lançamentos e preparar relatórios para contabilidade ou gestão.",
    value:
      "Importação de CSV, XLSX ou OFX, mapeamento de colunas com regras salvas e exportação dos dados organizados.",
    monetization:
      "Assinatura mensal ou pacotes de processamento para escritórios e pequenas e médias empresas.",
  },
  {
    id: "status-page",
    label: "Página de status",
    title: "Widget de status e página de avisos rápidos",
    problem:
      "Empresas de software, provedores e equipes operacionais precisam comunicar interrupções sem depender de redes sociais.",
    value:
      "Página pública leve com histórico de incidentes e avisos de operação normal, instabilidade ou manutenção.",
    monetization:
      "Plano gratuito com uma página e alertas básicos; planos pagos com equipe, domínio e notificações.",
  },
  {
    id: "contracts",
    label: "Contratos simples",
    title: "Gerador de contratos e termos simples",
    problem:
      "Autônomos e pequenos negócios precisam de documentos-base sem começar cada contrato do zero.",
    value:
      "Questionário guiado para preencher documentos como contratos de serviço, locação e termos básicos, com opção de editar e baixar.",
    monetization:
      "Pagamento por documento ou assinatura mensal para quem cria contratos com frequência.",
  },
];

const TEST_RESULTS = {
  bookings: {
    title: "Lembrete de agendamento simulado",
    detail:
      "Olá! Este é um lembrete do seu horário de amanhã. Confirme ou escolha reagendar. Nenhuma mensagem foi enviada.",
  },
  proposals: {
    title: "Prévia de proposta criada",
    detail:
      "Serviço: pacote inicial · Total: R$ 1.250,00 · Validade: 7 dias. Esta prévia não foi salva nem enviada.",
  },
  "price-monitor": {
    title: "Alerta de preço simulado",
    detail:
      "Produto de exemplo: preço anterior R$ 149,00; preço atual R$ 129,00. Nenhuma página externa foi consultada.",
  },
  "bio-links": {
    title: "Prévia da página de links",
    detail:
      "Sua página de exemplo reúne WhatsApp, catálogo e PIX em um único lugar. Nenhum link público foi criado.",
  },
  testimonials: {
    title: "Convite de avaliação preparado",
    detail:
      "A prévia solicita uma nota, o que o cliente mais gostou e uma autorização para publicar. Nenhum convite foi enviado.",
  },
  "sheet-cleaner": {
    title: "Prévia de planilha organizada",
    detail:
      "Datas e valores de exemplo foram padronizados nesta demonstração. Nenhum arquivo foi enviado ou alterado.",
  },
  "status-page": {
    title: "Status de demonstração",
    detail:
      "Serviço de exemplo: operacional. Esta alteração existe apenas na tela e não publica uma página de status.",
  },
  contracts: {
    title: "Prévia de contrato gerada",
    detail:
      "Rascunho de prestação de serviço com campos ilustrativos. Revise com um profissional antes de usar qualquer documento real.",
  },
};

export function runIdeaTest(ideaId) {
  return TEST_RESULTS[ideaId] ?? null;
}
