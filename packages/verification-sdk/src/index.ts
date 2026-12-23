import type { OpcoesWidget, ResultadoWidget } from "@age-verification/shared-types";
import { montar } from "@age-verification/verification-widget";

export const VERSAO_SDK = "0.2.0";

export function start(options: OpcoesWidget) {
  void montar(options).catch((error: unknown) => options.onError?.({
    code: "falha_verificacao",
    message: error instanceof Error ? error.message : "Falha ao abrir a verificação.",
  }));
}

export const AgeVerification = { start, VERSAO_SDK };
export type { OpcoesWidget, ResultadoWidget };
export default AgeVerification;

