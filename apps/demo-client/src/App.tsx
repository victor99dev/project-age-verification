import { useState } from "react";
import { start } from "@age-verification/verification-sdk";
import type { ResultadoWidget } from "@age-verification/shared-types";

const API_URL = (import.meta.env.VITE_API_URL ?? "http://localhost:8000").replace(/\/$/, "");
const scenarios = {
  real: "Usar câmera ou documento", approved: "Aprovação", rejected: "Reprovação",
  inconclusive: "Inconclusivo", expired: "Sessão expirada",
} as const;
type Scenario = keyof typeof scenarios;

async function api<T>(path: string, data: object, token?: string): Promise<T> {
  const response = await fetch(API_URL + "/api/v1/demo/" + path, {
    method: "POST", headers: {"Content-Type": "application/json",
      ...(token ? { Authorization: "Bearer " + token } : {})}, body: JSON.stringify(data),
  });
  if (!response.ok) throw new Error("Falha na demonstração (HTTP " + response.status + ").");
  return response.json() as Promise<T>;
}

export default function App() {
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("");
  const [content, setContent] = useState("");

  async function open(scenario: Scenario) {
    setBusy(true);
    setContent("");
    setStatus("");
    try {
      const session = await api<{ verificationId: string; sessionToken: string }>("sessoes", {scenario});
      async function complete(output: ResultadoWidget) {
        try {
          const result = output.result;
          setStatus(result?.status ?? output.reason ?? "error");
          if (!result?.thresholdMet) return;
          const proof = await api<{token: string}>(session.verificationId + "/comprovante", {}, session.sessionToken);
          const response = await api<{conteudo: string}>(
            session.verificationId + "/conteudo", proof, session.sessionToken);
          setContent(response.conteudo);
        } catch (error) {
          setStatus(error instanceof Error ? error.message : "Erro na validação.");
        } finally { setBusy(false); }
      }
      start({baseUrl: API_URL, sessionToken: session.sessionToken,
        onComplete: (result) => void complete(result),
        onError: (error) => { setStatus(error.message); setBusy(false); }});
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Erro na demonstração.");
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto flex min-h-screen max-w-2xl items-center px-5 py-10">
      <section className="w-full rounded-2xl border border-slate-700 bg-slate-900 p-6 sm:p-10">
        <p className="text-sm text-cyan-300">Demonstração local</p>
        <h1 className="mt-2 text-2xl font-bold text-white">Área exclusiva para maiores de 18 anos.</h1>
        <p className="mt-3 text-slate-300">Experimente o widget ou execute cenários com evidências sintéticas.</p>
        <div className="mt-6 grid gap-2 sm:grid-cols-2">
          {(Object.keys(scenarios) as Scenario[]).map((id) => (
            <button key={id} type="button" disabled={busy} onClick={() => void open(id)}
              className="rounded-lg border border-cyan-700 px-3 py-2 text-white disabled:opacity-50">
              {scenarios[id]}
            </button>
          ))}
        </div>
        <p className="mt-5 text-cyan-100" role="status">{status}</p>
        {content && <article className="mt-4 rounded-md bg-emerald-900 p-4 text-white">{content}</article>}
      </section>
    </main>
  );
}

