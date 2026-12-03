export const API_URL = (
  import.meta.env?.VITE_API_URL || "http://localhost:8000"
).replace(/\/+$/, "");

async function requestJson(path, options) {
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, options);
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error(
        "Não foi possível conectar à API de links. Confira VITE_API_URL e tente novamente.",
      );
    }
    throw error;
  }

  let body = null;
  try {
    body = await response.json();
  } catch (error) {
    if (response.ok) {
      throw new Error("A API de links retornou uma resposta inválida.");
    }
  }

  if (!response.ok) {
    if (response.status === 400) {
      throw new Error(
        body?.detail ||
          "A URL foi recusada. Confira o endereço e tente novamente.",
      );
    }
    if (response.status === 404) {
      throw new Error(
        "A rota de encurtamento não existe nesta API. Configure VITE_API_URL para o serviço de links.",
      );
    }
    if (response.status === 409) {
      throw new Error("Este apelido já está em uso. Escolha outro.");
    }
    if (response.status === 429) {
      throw new Error("Limite de solicitações excedido. Aguarde e tente novamente.");
    }
    throw new Error(
      body?.detail ||
        `Não foi possível concluir a solicitação (HTTP ${response.status}).`,
    );
  }

  return body;
}

export function shortenUrl({ url, custom_slug, website_hp = "" }) {
  return requestJson("/api/shorten", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      url,
      custom_slug: custom_slug || null,
      website_hp,
    }),
  });
}

export function getLinkStats(slug) {
  return requestJson(`/api/stats/${encodeURIComponent(slug)}`, {
    method: "GET",
  });
}

async function requestVideoApi(path, options, signal) {
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...options, signal });
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error("Não foi possível conectar ao serviço de conversão.");
    }
    throw error;
  }

  let body = null;
  try {
    body = await response.json();
  } catch (error) {
    if (response.ok) {
      throw new Error("O serviço de conversão retornou uma resposta inválida.");
    }
  }
  if (!response.ok) {
    throw new Error(
      body?.detail || `Não foi possível converter o vídeo (HTTP ${response.status}).`,
    );
  }
  return body;
}

export function createVideoConversion(file, outputFormat, signal) {
  return requestVideoApi(
    `/api/video-conversions?output_format=${encodeURIComponent(outputFormat)}`,
    {
      method: "POST",
      headers: { "Content-Type": file.type || "application/octet-stream" },
      body: file,
    },
    signal,
  );
}

export function getVideoConversionStatus(jobId, signal) {
  return requestVideoApi(
    `/api/downloads/${encodeURIComponent(jobId)}`,
    { method: "GET" },
    signal,
  );
}
