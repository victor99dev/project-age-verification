import { Link, useOutletContext } from "react-router-dom";
import type { RespostaHealth } from "@age-verification/shared-types";

interface ContextoLayout {
  health?: RespostaHealth;
  healthError: boolean;
}

const SECOES = [
  {
    titulo: "Laboratório",
    descricao: "Teste real de estimativa facial e prova de vida via webcam e MediaPipe.",
    to: "/laboratorio",
    disponivel: true,
  },
  {
    titulo: "Aplicações",
    descricao: "Chaves de API, domínios autorizados e limiares (Fase 5).",
    to: null,
    disponivel: false,
  },
  {
    titulo: "Verificações",
    descricao: "Sessões e resultados técnicos minimizados (Fase 5).",
    to: null,
    disponivel: false,
  },
  {
    titulo: "Configurações",
    descricao: "Modelos disponíveis, margens de decisão e privacidade (Fase 5).",
    to: null,
    disponivel: false,
  },
] as const;

export function VisaoGeralPage() {
  const { health, healthError } = useOutletContext<ContextoLayout>();

  return (
    <div className="space-y-6">
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { rotulo: "Total de verificações", valor: "—" },
          { rotulo: "Aprovações experimentais", valor: "—" },
          { rotulo: "Reprovações", valor: "—" },
          { rotulo: "Inconclusivos", valor: "—" },
        ].map((cartao) => (
          <div key={cartao.rotulo} className="rounded-xl border border-slate-200 bg-white p-4">
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
              {cartao.rotulo}
            </p>
            <p className="mt-2 text-2xl font-semibold text-slate-900">{cartao.valor}</p>
            <p className="mt-1 text-xs text-slate-400">Dados disponíveis a partir da Fase 5</p>
          </div>
        ))}
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-4">
        <h2 className="text-sm font-semibold text-slate-900">Estado dos serviços</h2>
        <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-3">
          <div className="flex justify-between sm:block">
            <dt className="text-slate-500">API / Banco</dt>
            <dd className="font-medium text-slate-800">
              {healthError ? "indisponível" : (health?.database ?? "…")}
            </dd>
          </div>
          <div className="flex justify-between sm:block">
            <dt className="text-slate-500">Versão</dt>
            <dd className="font-medium text-slate-800">{health?.version ?? "—"}</dd>
          </div>
          <div className="flex justify-between sm:block">
            <dt className="text-slate-500">Latência</dt>
            <dd className="font-medium text-slate-800">
              {health ? `${health.latency_ms} ms` : "—"}
            </dd>
          </div>
        </dl>
      </section>

      <section className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {SECOES.map((secao) =>
          secao.disponivel && secao.to ? (
            <Link
              key={secao.titulo}
              to={secao.to}
              className="group rounded-xl border border-slate-200 bg-white p-4 shadow-xs transition hover:border-slate-900"
            >
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-slate-900">{secao.titulo}</h3>
                <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-700">
                  Ativo
                </span>
              </div>
              <p className="mt-1.5 text-xs text-slate-500">{secao.descricao}</p>
              <span className="mt-3 inline-block text-xs font-medium text-slate-900 group-hover:underline">
                Abrir laboratório →
              </span>
            </Link>
          ) : (
            <div
              key={secao.titulo}
              className="rounded-xl border border-dashed border-slate-300 bg-white/60 p-4"
            >
              <h3 className="text-sm font-semibold text-slate-700">{secao.titulo}</h3>
              <p className="mt-1.5 text-xs text-slate-500">{secao.descricao}</p>
            </div>
          ),
        )}
      </section>
    </div>
  );
}
