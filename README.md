# Baixador de MP3

Este repositório contém uma interface React estática e uma API Python para
converter vídeos públicos ou playlists públicas do YouTube em MP3. As playlists
são processadas faixa a faixa, em sequência. Use apenas conteúdo que você tenha
autorização para baixar.

O fluxo online aceita somente YouTube, não recebe cookies, não autentica em
serviços e não tenta contornar DRM ou paywalls.

## Executar localmente

### API

Requer Python 3.12+ e FFmpeg instalado e disponível no `PATH`.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn app:app --reload
```

### Interface

Em outro terminal:

```powershell
cd frontend
npm install
npm run dev
```

A interface usa `http://localhost:8000` como API local por padrão. Para apontar
para outra API, copie `.env.example` para `.env.local` e altere
`VITE_API_BASE_URL`.

## Publicar

### Backend no Render

Crie um Blueprint a partir do repositório, usando `render.yaml`. Configure
`ALLOWED_ORIGINS` com a origem exata do GitHub Pages, por exemplo
`https://usuario.github.io`. O Blueprint configura a confiança no proxy do
Render para obter o IP do cliente; mantenha essa configuração somente quando
o serviço estiver atrás do proxy da plataforma.

O plano gratuito do Render é para hobby: a instância pode dormir após 15
minutos sem tráfego, levar cerca de um minuto para acordar, reiniciar e apagar
arquivos temporários. O serviço limita a uma conversão simultânea, três novas
conversões por IP a cada 15 minutos, vídeos individuais de até duas horas e
arquivos de até 200 MB. Cada playlist pode ter até 120 faixas, com duração
combinada de até 10 horas e até seis horas de processamento sequencial. Cada
faixa individual pode levar até 30 minutos. Os arquivos concluídos expiram
após 30 minutos. Como o plano gratuito pode reiniciar a instância a qualquer
momento e apaga arquivos temporários, playlists longas são processadas como
melhor esforço e podem perder o progresso; não há retomada automática após
reinícios. Não use como serviço de produção ou para tráfego público sem
autenticação e armazenamento apropriados.

### Frontend no GitHub Pages

1. Publique o repositório no GitHub e habilite Pages com a origem **GitHub Actions**.
2. Em **Settings → Secrets and variables → Actions → Variables**, crie
   `VITE_API_BASE_URL` com a URL HTTPS do backend do Render.
3. Ajuste a branch `main` em `.github/workflows/deploy-frontend.yml` se o
   repositório usar outra branch. O workflow publica a interface em cada push.
4. No Render, inclua a origem real do site em `ALLOWED_ORIGINS`.

GitHub Pages hospeda somente os arquivos estáticos; o backend precisa continuar
hospedado separadamente.

## Verificações

```powershell
cd backend
python -m unittest discover -v
cd ..\frontend
npm test
npm run build
```
