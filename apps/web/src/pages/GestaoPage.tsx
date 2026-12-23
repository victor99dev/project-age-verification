import { useEffect, useState } from "react";
import { API_URL } from "../lib/api";

const field = "w-full rounded-md border border-slate-300 px-3 py-2";
const button = "rounded-md bg-slate-900 px-4 py-2 text-white";
const panel = "mb-5 rounded-xl border border-slate-200 bg-white p-5";
const methods = ["facial", "liveness", "documento"];
let dashboardKey = "";

type AppInfo = {
  id: string; nome: string; dominios_autorizados: string[]; idade_minima: number;
  expiracao_sessao_minutos: number; metodos_permitidos: string[];
  chave_api_prefixo: string; apiKey?: string;
};
type Verification = {
  verificationId: string; applicationId: string; status: string;
  ageThreshold: number; method: string; createdAt: string; processingMs: number;
};
type Stats = {total: number; statuses: Record<string,number>; averageMs: number};
type Config = {idadeMinima: number; margem: number; liveness: number; uploadMaxMb: number;
  modelos: Record<string, boolean>};

async function api<T>(path: string, key: string, init: RequestInit = {}) {
  const response = await fetch(API_URL + "/api/v1/" + path, {
    ...init, cache: "no-store",
    headers: {"X-Admin-Key": key, ...(init.body ? {"Content-Type": "application/json"} : {})},
  });
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(typeof data.detail === "string" ? data.detail : "Verifique os dados informados.");
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}

export function GestaoPage({ page }: {page: "overview" | "apps" | "sessions" | "settings"}) {
  const [key, setKey] = useState(dashboardKey);
  const [error, setError] = useState("");
  const [apps, setApps] = useState<AppInfo[]>([]);
  const [sessions, setSessions] = useState<Verification[]>([]);
  const [stats, setStats] = useState<Stats>();
  const [config, setConfig] = useState<Config>();
  const [editing, setEditing] = useState<AppInfo>();
  const [createdKey, setCreatedKey] = useState("");
  const [revision, refresh] = useState(0);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!key) return;
    let active = true;
    async function load() {
      setError("");
      try {
        if (page === "apps") {
          const rows = await api<AppInfo[]>("aplicacoes", key);
          if (active) setApps(rows);
        } else if (page === "sessions") {
          const rows = await api<Verification[]>("verificacoes", key);
          if (active) setSessions(rows);
        } else if (page === "overview") {
          const result = await api<Stats>("painel/indicadores", key);
          if (active) setStats(result);
        } else {
          const result = await api<Config>("painel/configuracoes", key);
          if (active) setConfig(result);
        }
      } catch (failure) {
        if (active) setError(failure instanceof Error ? failure.message : "Consulta indisponível.");
      }
    }
    void load();
    return () => { active = false; };
  }, [key, page, revision]);

  const title = {overview: "Visão geral", apps: "Aplicações", sessions: "Verificações", settings: "Configurações"}[page];
  return (
    <section>
      <h1 className="mb-5 text-2xl font-semibold">{title}</h1>
      <form className={panel + " flex flex-wrap items-end gap-3"} onSubmit={(event) => {
        event.preventDefault();
        const accessKey = String(new FormData(event.currentTarget).get("key"));
        dashboardKey = accessKey;
        setKey(accessKey);
        refresh((n) => n + 1);
      }}>
        <label className="grid gap-1">Chave administrativa
          <input name="key" type="password" autoComplete="off" required className={field} />
        </label>
        <button className={button}>{key ? "Atualizar acesso" : "Acessar painel"}</button>
      </form>
      {error && <p role="alert" className="mb-4 text-red-700">{error}</p>}
      {page === "overview" && stats && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {[
            ["Total", stats.total], ["Aprovações experimentais", stats.statuses.approved_experimental ?? 0],
            ["Reprovações", stats.statuses.rejected ?? 0], ["Inconclusivos", stats.statuses.inconclusive ?? 0],
            ["Processamento médio", stats.averageMs.toFixed(1) + " ms"],
          ].map(([label, value]) => <section key={label} className={panel}>
            <h2>{label}</h2><strong className="text-2xl">{value}</strong>
          </section>)}
        </div>
      )}
      {page === "apps" && key && <>
        <form key={editing?.id ?? "new"} className={panel + " grid gap-3"} onSubmit={async (event) => {
          event.preventDefault();
          setSaving(true);
          setError("");
          setCreatedKey("");
          const data = new FormData(event.currentTarget);
          try {
            const result = await api<AppInfo>("aplicacoes" + (editing ? "/" + editing.id : ""), key, {
              method: editing ? "PUT" : "POST",
              body: JSON.stringify({nome: data.get("nome"), idade_minima: Number(data.get("age")),
                dominios_autorizados: String(data.get("origins")).split(/\s*,\s*/).filter(Boolean),
                metodos_permitidos: data.getAll("method"), expiracao_sessao_minutos: Number(data.get("ttl"))}),
            });
            if (result.apiKey) setCreatedKey(result.apiKey);
            setEditing(undefined);
            refresh((n) => n + 1);
          } catch (failure) { setError(String(failure)); }
          finally { setSaving(false); }
        }}>
          <h2 className="font-semibold">{editing ? "Editar aplicação" : "Nova aplicação"}</h2>
          <label>Nome<input className={field} name="nome" defaultValue={editing?.nome} required maxLength={120} /></label>
          <label>Origens autorizadas, separadas por vírgula
            <input className={field} name="origins" placeholder="http://localhost:3001" defaultValue={editing?.dominios_autorizados.join(", ")} required />
          </label>
          <div className="grid gap-3 sm:grid-cols-2">
            <label>Idade mínima<input className={field} name="age" type="number" min="18" max="120" defaultValue={editing?.idade_minima ?? 18} required /></label>
            <label>Expiração em minutos<input className={field} name="ttl" type="number" min="1" max="1440" defaultValue={editing?.expiracao_sessao_minutos ?? 15} required /></label>
          </div>
          <fieldset className="flex flex-wrap gap-4"><legend>Métodos permitidos</legend>
            {methods.map((method) => <label key={method}><input name="method" type="checkbox"
              value={method} defaultChecked={editing?.metodos_permitidos.includes(method) ?? true} /> {method}</label>)}
          </fieldset>
          <div className="flex gap-3"><button className={button} disabled={saving}>Salvar aplicação</button>
            {editing && <button type="button" onClick={() => setEditing(undefined)}>Cancelar edição</button>}</div>
        </form>
        {createdKey && <label className="mb-4 block">Chave privada exibida uma única vez
          <input className={field} value={createdKey} readOnly onFocus={(event) => event.target.select()} /></label>}
        {apps.map((app) => <article className={panel} key={app.id}>
          <h2 className="font-semibold">{app.nome}</h2>
          <p className="break-words">{app.dominios_autorizados.join(", ") || "Acesso revogado"}</p>
          {app.chave_api_prefixo && <div className="mt-3 flex gap-4">
            <button onClick={() => {setEditing(app); setCreatedKey("");}}>Editar</button>
            <button onClick={async () => {
              if (!window.confirm("Revogar o acesso desta aplicação?")) return;
              try { await api("aplicacoes/" + app.id, key, {method:"DELETE"}); refresh((n) => n + 1); }
              catch (failure) {setError(String(failure));}
            }}>Revogar</button>
          </div>}
        </article>)}
      </>}
      {page === "sessions" && key && <div className="overflow-auto">
        <table className="w-full min-w-max text-left"><caption className="text-left">Até 200 sessões recentes</caption>
          <thead><tr>{["Sessão","Aplicação","Estado","Método","Criação","Tempo"].map((heading) => <th key={heading} className="p-2">{heading}</th>)}</tr></thead>
          <tbody>{sessions.map((row) => <tr key={row.verificationId} className="border-b border-slate-200">
            {[row.verificationId, row.applicationId, row.status, row.method,
              new Date(row.createdAt).toLocaleString("pt-BR"), row.processingMs.toFixed(1) + " ms"].map((value, i) => <td key={i} className="p-2">{value}</td>)}
          </tr>)}</tbody>
        </table>
      </div>}
      {page === "settings" && config && <div className={panel + " space-y-3"}>
        <p>Limiar padrão de {config.idadeMinima} anos e margem facial de {config.margem} anos.</p>
        <p>Limiar experimental de prova de vida {config.liveness}. Upload de até {config.uploadMaxMb} MB por arquivo.</p>
        <p>Processamento temporário. O histórico contém somente resultados técnicos.</p>
        <ul>{Object.entries(config.modelos).map(([name, available]) =>
          <li key={name}>{name} · {available ? "Presente" : "Indisponível"}</li>)}</ul>
      </div>}
    </section>
  );
}

