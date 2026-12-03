# Baixador de MP3

O frontend oferece downloads do aplicativo para Windows (EXE) e Android (APK),
um encurtador de links, um gerador de QR Codes estáticos e um conversor de
arquivos de vídeo para GIF, MP4, WebM, MP3 ou WAV. O QR é gerado
inteiramente no navegador: conteúdo, logotipo e opções visuais não são enviados
para o backend.
Também inclui a aba **Ideias SaaS**, com oito propostas em um menu lateral e
demonstrações locais para testar cada conceito sem enviar dados à API.

O backend FastAPI fornece as rotas das ferramentas, redirecionamento para links
curtos e downloads dos instaladores.

## Executar localmente

### Backend

Requer Python 3.12+, MongoDB e FFmpeg/FFprobe instalados e disponíveis no
`PATH` para conversões de vídeo.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
$env:MONGODB_URI = "mongodb://localhost:27017"
$env:DESKTOP_INSTALLER_ROOT = "C:\Users\user\Documents\Baixador de MP3-windows-desktop-installer"
uvicorn app:app --reload
```

O encurtador usa `MONGODB_URI`; `MONGODB_DATABASE` é opcional (padrão
`baixador_mp3`) e `PUBLIC_BASE_URL` define o domínio dos links curtos. As rotas
do serviço são:

- `POST /api/shorten`
- `GET /api/stats/{slug}`
- `GET /{slug}` (redireciona e incrementa os cliques)
- `GET /api/installers/windows`
- `GET /api/installers/android`
- `POST /api/video-conversions?output_format=gif|mp4|webm|mp3|wav` (envie o
  arquivo de vídeo como corpo da requisição; limite de 200 MB e 2 horas)
- `GET /api/downloads/{id}` e `GET /api/downloads/{id}/file`

Arquivos enviados e convertidos são removidos automaticamente após 30 minutos.

Em execução local, os caminhos padrão apontam para os artefatos do projeto
desktop. No Render, os arquivos ficam em `backend\installers\` e são incluídos
na imagem Docker. O APK disponível é um build **debug** de aproximadamente
89 MB.

### Frontend

Em outro terminal:

```powershell
cd frontend
npm install
npm run dev
```

O Vite informa a URL local (normalmente `http://localhost:5173`). Copie
`frontend/.env.example` para `frontend/.env.local` e configure `VITE_API_URL`
se o backend estiver em outro endereço. `VITE_WINDOWS_DOWNLOAD_URL` e
`VITE_ANDROID_DOWNLOAD_URL` são opcionais e substituem as rotas de download da
API por URLs diretas.

## Publicar os downloads

Os instaladores (aproximadamente 104 MB para o EXE e 89 MB para o APK) são
servidos como anexos pelas rotas `/api/installers/windows` e
`/api/installers/android`. Os binários são versionados com Git LFS porque o
EXE ultrapassa o limite de 100 MB por arquivo do GitHub. Antes de publicar,
instale Git LFS (`git lfs install`) e confirme que os objetos LFS foram enviados
junto com o commit; a imagem Docker copia `backend\installers\` para
`/app/installers`. Assim, o download não depende dos links ou da cota do Drive.

O frontend também oferece um botão de tema escuro no cabeçalho. Na primeira
visita, segue a preferência do sistema operacional e depois lembra a escolha
no navegador.

O `render.yaml` publica o frontend como Static Site e a API como Web Service,
ligando automaticamente `VITE_API_URL` e `ALLOWED_ORIGINS` às URLs públicas de
cada serviço. Ao sincronizar o Blueprint no Render, informe `MONGODB_URI`.
Em plano gratuito, a API pode dormir após
inatividade; o frontend estático continua disponível, mas as primeiras
chamadas podem aguardar o backend iniciar.

No GitHub, em **Settings → Pages → Build and deployment**, selecione **GitHub
Actions** como a fonte de publicação. Se estiver selecionada a branch `main`,
GitHub Pages renderiza o `README.md` como uma página Jekyll em vez de servir
`frontend/dist`. Em **Settings → Secrets and variables → Actions → Variables**,
crie `VITE_API_URL` com a URL HTTPS do backend. O workflow também aceita o nome
antigo `VITE_API_BASE_URL`. Um smoke test no workflow verifica se a página
publicada contém a raiz React e falha com uma instrução clara se Pages servir
outro conteúdo.

## Verificações

```powershell
cd backend
python -m unittest discover -v
cd ..\frontend
npm test
npm run build
```
