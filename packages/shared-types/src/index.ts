/**
 * Contratos compartilhados da plataforma Age Verification.
 * Espelham a API REST (spec §11) e o domínio do backend (`domain/verificacao.py`).
 * As chaves JSON seguem o padrão em inglês definido na spec; comentários em pt-BR.
 */

/** Estados possíveis de uma verificação (motor de decisão — spec §10). */
export type StatusVerificacao =
  | "pending"
  | "processing"
  | "approved_experimental"
  | "rejected"
  | "inconclusive"
  | "expired"
  | "cancelled"
  | "error";

/** Métodos de evidência aceitos na captura. */
export type MetodoCaptura = "facial" | "liveness" | "documento";

/** Método que produziu a decisão final. */
export type MetodoResultado = "facial_age_estimation" | "document_ocr" | "mixed";

/** Resposta de GET /api/v1/health. */
export interface RespostaHealth {
  status: "ok" | "degraded";
  service: string;
  version: string;
  environment: string;
  database: "ok" | "unavailable";
  latency_ms: number;
}

/** Sessão de verificação criada por POST /api/v1/verificacoes. */
export interface SessaoVerificacao {
  verificationId: string;
  status: StatusVerificacao;
  ageThreshold: number;
  allowedMethods: MetodoCaptura[];
  expiresAt: string;
  environment: "sandbox";
}

/** Resposta final entregue à aplicação cliente (spec §11). Não contém dados pessoais. */
export interface ResultadoVerificacao {
  verificationId: string;
  status: StatusVerificacao;
  ageThreshold: number;
  thresholdMet: boolean;
  method: MetodoResultado;
  environment: "sandbox";
  certified: boolean;
}

/** Claims do comprovante etário (JWT assimétrico — spec §12). */
export interface ComprovanteEtario {
  /** Identificador único do token (proteção contra reutilização). */
  jti: string;
  /** Identificador da verificação. */
  verificationId: string;
  /** Emissor (plataforma). */
  iss: string;
  /** Aplicação destinatária. */
  aud: string;
  /** Limiar etário aplicado. */
  ageThreshold: number;
  /** Resultado emitido. */
  status: StatusVerificacao;
  /** Data de emissão (epoch seconds). */
  iat: number;
  /** Data de expiração (epoch seconds). */
  exp: number;
  /** Ambiente experimental. */
  environment: "sandbox";
}

/** Payload entregue ao callback `onComplete` do widget. */
export interface ResultadoWidget {
  ok: boolean;
  result?: ResultadoVerificacao;
  /** Motivo quando não há resultado (ex.: cancelled, expired). */
  reason?: "cancelled" | "expired" | "error";
  /** Descrição técnica curta (nunca dados pessoais). */
  detail?: string;
}

/** Opções de inicialização do widget (spec §14). */
export interface OpcoesWidget {
  /** Token temporário de sessão criado pelo backend da aplicação cliente. */
  sessionToken: string;
  /** URL base da plataforma (padrão: http://localhost:8000). */
  baseUrl?: string;
  /** Callback de conclusão da verificação. */
  onComplete?: (resultado: ResultadoWidget) => void;
  /** Callback de erro irrecuperável. */
  onError?: (erro: { code: string; message: string }) => void;
}
