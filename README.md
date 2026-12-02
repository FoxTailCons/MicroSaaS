# Micro-SaaS Hub

Plataforma modular de Micro-SaaS reunindo 8 ferramentas B2B/utilitárias em uma única arquitetura compartilhada.

## Arquitetura

### Stack Tecnológica

**Frontend:**
- React (Vite), React Router, Tailwind CSS
- `lucide-react` para ícones
- `jspdf` / `html2canvas` para geração de PDF client-side

**Backend:**
- Python 3.11+ com FastAPI
- `motor` (MongoDB assíncrono)
- `pydantic` para validação de schemas
- `python-jose` (JWT)
- `passlib[bcrypt]` para hash de senha
- `slowapi` (rate limiting)
- `httpx` (checagens assíncronas e webhooks)

**Banco de Dados:**
- MongoDB (`MONGO_URI` via `.env`)

## Estrutura de Diretórios

```
backend/
  app/
    core/          # Autenticação, config, middleware, modelos
    modules/       # 8 módulos de Micro-SaaS
    api/           # Routers de API

frontend/
  src/
    core/          # AppShell, componentes compartilhados
    modules/       # 8 módulos de interface
```

## Módulos (8)

1. **/bookings** - Agendamento + Confirmação via WhatsApp
2. **/proposals** - Gerador de Orçamentos e Propostas com aprovação por link
3. **/price-monitor** - Monitor de Preços e Disponibilidade de URLs
4. **/bio-links** - Página de Link-na-Bio focada em Conversão
5. **/testimonials** - Coletor de Depoimentos e Prova Social
6. **/sheet-cleaner** - Conversor e Organizador de Planilhas/Extratos
7. **/status-page** - Página de Status e Avisos Rápidos
8. **/contracts** - Gerador de Contratos Simples e Termos

## Plano de Contas

### Plano Free
- Limites rígidos por feature (ex: máximo 3 bookings, 3 proposals, 3 URLs monitoradas, 5 testimonials, 1 contrato)
- Retorna HTTP 402 Payment Required quando limite excedido

### Plano Pro
- Todos os limites ilimitados (`-1`)
- Recursos avançados (remoção de marca d'água, análises avançadas, etc.)

## Variáveis de Ambiente

### Backend (.env)

```env
# MongoDB
MONGODB_URI=mongodb://admin:secret@mongo:27017
MONGODB_DATABASE=micro_saas

# Segurança
SECRET_KEY=micro-saas-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=43200  # 30 days
REFRESH_TOKEN_EXPIRE_DAYS=30

# Aplicação
FRONTEND_URL=http://localhost:5173

# yt-dlp cookies
YT_DLP_COOKIES_PATH=/etc/secrets/cookies.txt
```

### Frontend (.env)

```env
VITE_API_URL=http://localhost:8000/api
VITE_FRONTEND_URL=http://localhost:5173
```

## Execução com Docker

```bash
# Subir todos os serviços
docker-compose up -d

# Acessar:
- Frontend: http://localhost:5173
- API: http://localhost:8000
- Health check: http://localhost:8000/api/health

# Ver logs
docker-compose logs -f [servico]

# Parar
docker-compose down
```

## Desenvolvimento Local (sem Docker)

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env  # Configure as variáveis
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

## Rotas da API Principais

### Autenticação
- `POST /api/auth/register` - Registro de usuário
- `POST /api/auth/login` - Login
- `GET /api/auth/me` - Perfil do usuário (protegido)

### Módulos (todos protegidos por JWT)
- `GET/POST /api/bookings/` - Agendamentos
- `GET/POST /api/proposals/` - Propostas
- `GET/POST /api/price-monitor/` - Monitor de preços
- `GET/POST /api/bio-links/` - Links na bio
- `GET/POST /api/testimonials/` - depoimentos
- `GET/POST /api/sheet-cleaner/` - Limpeza de planilhas
- `GET/POST /api/status-page/` - Status page
- `GET/POST /api/contracts/` - Contratos

### Middleware de Plano
- `check_plan_limit(feature_key)` - Bloqueia criação acima da cota do plano free
  - Retorna HTTP 402 com mensagem clara de upgrade quando limite excedido