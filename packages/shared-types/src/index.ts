export type StatusVerificacao =
  | "pending"
  | "processing"
  | "approved_experimental"
  | "rejected"
  | "inconclusive"
  | "expired"
  | "cancelled"
  | "error";

export type MetodoCaptura = "facial" | "liveness" | "documento";

export type MetodoResultado = "facial_age_estimation" | "document_ocr" | "mixed";

export interface RespostaHealth {
  status: "ok" | "degraded";
  service: string;
  version: string;
  environment: string;
  database: "ok" | "unavailable";
  latency_ms: number;
}

export interface SessaoVerificacao {
  verificationId: string;
  status: StatusVerificacao;
  ageThreshold: number;
  allowedMethods: MetodoCaptura[];
  expiresAt: string;
  environment: "sandbox";
}

export interface ResultadoVerificacao {
  verificationId: string;
  status: StatusVerificacao;
  ageThreshold: number;
  thresholdMet: boolean;
  method: MetodoResultado;
  environment: "sandbox";
  certified: boolean;
}

export interface ComprovanteEtario {
  jti: string;
  verificationId: string;
  iss: string;
  aud: string;
  ageThreshold: number;
  status: StatusVerificacao;
  iat: number;
  exp: number;
  environment: "sandbox";
}

export interface ResultadoWidget {
  ok: boolean;
  result?: ResultadoVerificacao;
  reason?: "cancelled" | "expired" | "error";
  detail?: string;
}

export interface OpcoesWidget {
  sessionToken: string;
  baseUrl?: string;
  onComplete?: (resultado: ResultadoWidget) => void;
  onError?: (erro: { code: string; message: string }) => void;
}
