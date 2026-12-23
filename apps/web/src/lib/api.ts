export const API_URL = (import.meta.env.VITE_API_URL ?? "http://localhost:8000").replace(
  /\/$/,
  "",
);

export interface QualidadeBackend {
  apto: boolean;
  nitidez: number;
  iluminacao: number;
  tamanho_rosto_px: number;
  motivo: string | null;
}

export interface RespostaLaboratorioFace {
  resultado: "experimental" | "inconclusivo";
  idade_estimada: number | null;
  faixa_etaria: string | null;
  limiar: number;
  qualidade: QualidadeBackend;
  modelo: string;
  tempo_processamento_ms: number;
  motivo: string | null;
  limitacao: string;
}

export interface RespostaLaboratorioLiveness {
  resultado: "aprovado_experimental" | "reprovado" | "inconclusivo" | "erro";
  anti_spoofing: {
    modelo: string;
    score_live: number | null;
    frames_analisados: number;
    apto: boolean;
  };
  analise_temporal: {
    piscadas: number;
    variancia_luminosidade: number;
    movimento_medio: number;
    frames_uteis: number;
  };
  desafio: string;
  desafio_concluido: boolean;
  tempo_processamento_ms: number;
  motivo: string | null;
  limitacoes: string[];
}

export class ErroApiLaboratorio extends Error {
  readonly status: number;
  readonly codigo?: string;

  constructor(mensagem: string, status: number, codigo?: string) {
    super(mensagem);
    this.name = "ErroApiLaboratorio";
    this.status = status;
    this.codigo = codigo;
  }
}

async function tratarResposta<T>(resposta: Response): Promise<T> {
  if (resposta.ok) {
    return (await resposta.json()) as T;
  }

  let corpo: { erro?: string; detalhe?: string; detail?: string } | null = null;
  try {
    corpo = (await resposta.json()) as { erro?: string; detalhe?: string; detail?: string };
  } catch {
    corpo = null;
  }

  if (resposta.status === 503) {
    throw new ErroApiLaboratorio(
      corpo?.detalhe ?? "Modelo de IA indisponível no backend no momento.",
      503,
      corpo?.erro ?? "modelo_indisponivel",
    );
  }

  if (resposta.status === 422) {
    throw new ErroApiLaboratorio(
      corpo?.detalhe ?? corpo?.detail ?? "Imagem ou sequência de frames inválida para análise.",
      422,
      corpo?.erro ?? "entrada_invalida",
    );
  }

  throw new ErroApiLaboratorio(
    corpo?.detalhe ?? corpo?.detail ?? `Erro HTTP ${resposta.status} ao consultar a API.`,
    resposta.status,
    corpo?.erro,
  );
}

export async function enviarEstimativaFacial(frame: Blob): Promise<RespostaLaboratorioFace> {
  const formData = new FormData();
  formData.append("file", frame, "captura.jpg");

  let resposta: Response;
  try {
    resposta = await fetch(`${API_URL}/api/v1/laboratorio/face`, {
      method: "POST",
      body: formData,
    });
  } catch {
    throw new ErroApiLaboratorio(
      `Não foi possível conectar à API em ${API_URL}. Verifique se o backend está em execução.`,
      0,
      "rede_indisponivel",
    );
  }

  return tratarResposta<RespostaLaboratorioFace>(resposta);
}

/** Sinais medidos no navegador durante a captura dos frames da prova de vida. */
export interface EvidenciasLiveness {
  piscadas: number;
  boca_aberta: boolean;
  desvio_horizontal: number;
}

export async function enviarProvaDeVida(
  frames: Blob[],
  desafio: string,
  framesIntervaloMs: number,
  evidencias?: string,
): Promise<RespostaLaboratorioLiveness> {
  const formData = new FormData();
  frames.forEach((blob, indice) => {
    formData.append("frames", blob, `frame_${indice + 1}.jpg`);
  });
  formData.append("desafio", desafio);
  formData.append("frames_intervalo_ms", String(Math.round(framesIntervaloMs)));
  if (evidencias) {
    formData.append("evidencias", evidencias);
  }

  let resposta: Response;
  try {
    resposta = await fetch(`${API_URL}/api/v1/laboratorio/liveness`, {
      method: "POST",
      body: formData,
    });
  } catch {
    throw new ErroApiLaboratorio(
      `Não foi possível conectar à API em ${API_URL}. Verifique se o backend está em execução.`,
      0,
      "rede_indisponivel",
    );
  }

  return tratarResposta<RespostaLaboratorioLiveness>(resposta);
}

export interface RespostaLaboratorioDocumento {
  resultado: "leitura_realizada" | "inconclusivo";
  tipo_documento: "rg" | "cin" | "cnh" | null;
  documento: {
    data_nascimento: string | null;
    idade_calculada: number | null;
    campos_encontrados: Record<string, boolean>;
    confianca_media: number;
    texto_ilegivel: boolean;
    motivo_ilegibilidade: string | null;
  };
  deteccao: {
    documento_detectado: boolean;
    perspectiva_corrigida: boolean;
  };
  modelo: string;
  tempo_processamento_ms: number;
  motivo: string | null;
  limitacao: string;
  limitacoes: string[];
}

export async function enviarDocumentoLaboratorio(
  arquivo: Blob | File,
  tipoDocumento?: string,
): Promise<RespostaLaboratorioDocumento> {
  const formData = new FormData();
  const nomeArquivo = arquivo instanceof File && arquivo.name ? arquivo.name : "documento.jpg";
  formData.append("file", arquivo, nomeArquivo);
  if (tipoDocumento && tipoDocumento !== "auto") {
    formData.append("tipo", tipoDocumento);
  }

  let resposta: Response;
  try {
    resposta = await fetch(`${API_URL}/api/v1/laboratorio/documento`, {
      method: "POST",
      body: formData,
    });
  } catch {
    throw new ErroApiLaboratorio(
      `Não foi possível conectar à API em ${API_URL}. Verifique se o backend está em execução.`,
      0,
      "rede_indisponivel",
    );
  }

  return tratarResposta<RespostaLaboratorioDocumento>(resposta);
}
