import { useQuery } from "@tanstack/react-query";
import { Link, NavLink, Outlet } from "react-router-dom";
import type { RespostaHealth } from "@age-verification/shared-types";
import { API_URL } from "../lib/api";

async function buscarHealth(): Promise<RespostaHealth> {
  const resposta = await fetch(`${API_URL}/api/v1/health`);
  if (!resposta.ok) {
    throw new Error(`API indisponível (HTTP ${resposta.status})`);
  }
  return (await resposta.json()) as RespostaHealth;
}

const LINKS_NAV = [
  { to: "/", label: "Visão geral", ativo: true },
  { to: "/laboratorio", label: "Laboratório", ativo: true },
  { to: "/laboratorio/documento", label: "Documentos", ativo: true },
  { to: "/aplicacoes", label: "Aplicações", ativo: true },
  { to: "/verificacoes", label: "Verificações", ativo: true },
  { to: "/configuracoes", label: "Configurações", ativo: true },
] as const;

export function Layout() {
  const { data, isError, isLoading, refetch, isFetching } = useQuery({
    queryKey: ["health"],
    queryFn: buscarHealth,
    refetchInterval: 30_000,
  });

  const disponivel = data?.status === "ok";

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-6">
            <Link to="/" className="flex items-center gap-2.5">
              <span className="flex size-8 items-center justify-center rounded-lg bg-slate-900 text-xs font-bold text-white">
                AV
              </span>
              <div>
                <span className="block text-sm font-semibold tracking-tight text-slate-900">
                  Age Verification
                </span>
                <span className="block text-[11px] text-slate-500">
                  Plataforma experimental — POC
                </span>
              </div>
            </Link>

            <nav aria-label="Navegação principal" className="hidden items-center gap-1 md:flex">
              {LINKS_NAV.map((item) =>
                item.ativo ? (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.to === "/" || item.to === "/laboratorio"}
                    className={({ isActive }) =>
                      `rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
                        isActive
                          ? "bg-slate-900 text-white"
                          : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                      }`
                    }
                  >
                    {item.label}
                  </NavLink>
                ) : (
                  <span
                    key={item.to}
                    title="Disponível a partir da Fase 5"
                    className="cursor-not-allowed rounded-lg px-3 py-1.5 text-sm font-medium text-slate-400"
                  >
                    {item.label}
                  </span>
                ),
              )}
            </nav>
          </div>

          <div className="flex items-center gap-2 text-xs sm:text-sm">
            <span
              className={`inline-block size-2.5 rounded-full ${
                isLoading
                  ? "bg-amber-400"
                  : disponivel
                    ? "bg-emerald-500"
                    : "bg-red-500"
              }`}
              aria-hidden
            />
            <span className="text-slate-600">
              {isLoading
                ? "Verificando serviços…"
                : disponivel
                  ? "Serviços disponíveis"
                  : "API indisponível"}
            </span>
            <button
              type="button"
              onClick={() => void refetch()}
              disabled={isFetching}
              className="ml-1 rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-50 disabled:opacity-50"
            >
              {isFetching ? "Atualizando…" : "Atualizar"}
            </button>
          </div>
        </div>

        <nav
          aria-label="Navegação móvel"
          className="flex items-center gap-1 overflow-x-auto border-t border-slate-100 px-4 py-2 md:hidden"
        >
          {LINKS_NAV.filter((i) => i.ativo).map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/" || item.to === "/laboratorio"}
              className={({ isActive }) =>
                `whitespace-nowrap rounded-lg px-3 py-1 text-xs font-medium ${
                  isActive ? "bg-slate-900 text-white" : "text-slate-600 hover:bg-slate-100"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6 sm:py-8">
        <Outlet context={{ health: data, healthError: isError }} />

        <footer className="mt-10 border-t border-slate-200 pt-4 text-xs text-slate-400">
          POC experimental — não homologada, não certificada e não constituída como prova de idade
          cronológica.{" "}
          {isError && <span className="text-red-500">Detalhe: API em {API_URL}</span>}
        </footer>
      </main>
    </div>
  );
}
