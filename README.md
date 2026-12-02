# Baixador de MP3

O frontend oferece downloads do aplicativo para Windows (EXE) e Android (APK),
um encurtador de links e um gerador de QR Codes estáticos. O QR é gerado
inteiramente no navegador: conteúdo, logotipo e opções visuais não são enviados
para o backend.

O conversor online não é mais apresentado pelo frontend. O backend FastAPI
fornece as rotas do encurtador, redirecionamento para links curtos e downloads
dos instaladores.

## Executar localmente

### Backend

Requer Python 3.12+, MongoDB e FFmpeg instalado e disponível no `PATH` (o
FFmpeg é usado apenas pelas rotas legadas de conversão).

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

Os caminhos locais padrão dos instaladores são `dist\BaixadorMP3-Setup.exe` e
`android\app\build\outputs\apk\debug\app-debug.apk` dentro do projeto desktop.
Configure `WINDOWS_INSTALLER_PATH` ou `ANDROID_INSTALLER_PATH` para substituí-los.
O APK disponível é um build **debug** de aproximadamente 89 MB.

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

Os instaladores têm cerca de 104 MB (EXE) e 89 MB (APK); por isso, não são
incluídos no repositório nem na imagem Docker. Hospede cada arquivo em
armazenamento HTTPS e configure `WINDOWS_INSTALLER_URL` e
`ANDROID_INSTALLER_URL` no ambiente do backend. Para links compartilhados do
Google Drive (`https://drive.google.com/file/d/ID/view`), a API processa a
confirmação e transmite o arquivo como anexo do próprio site. Para outras URLs
HTTPS, a API redireciona diretamente. Os arquivos precisam estar acessíveis
publicamente no Drive; o tráfego passa pela API e conta para os limites de
banda do Render.

O frontend também oferece um botão de tema escuro no cabeçalho. Na primeira
visita, segue a preferência do sistema operacional e depois lembra a escolha
no navegador.

O `render.yaml` publica o frontend como Static Site e a API como Web Service,
ligando automaticamente `VITE_API_URL` e `ALLOWED_ORIGINS` às URLs públicas de
cada serviço. Os links públicos do Drive já estão no Blueprint; ao sincronizá-lo
no Render, informe `MONGODB_URI`. Em plano gratuito, a API pode dormir após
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
