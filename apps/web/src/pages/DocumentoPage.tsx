import { useState } from "react";
import { API_URL } from "../lib/api";

export function DocumentoPage() {
  const [output, setOutput] = useState<Record<string, unknown>>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  return <section className="space-y-4">
    <h1 className="text-2xl font-semibold">Leitura documental e comparação facial</h1>
    <p>Use um RG, CIN ou CNH sintético. A leitura é experimental e não autentica o documento.</p>
    <form className="grid max-w-lg gap-4 rounded-xl bg-white p-5" onSubmit={async (event) => {
      event.preventDefault();
      const data = new FormData(event.currentTarget);
      if (!(data.get("selfie") as File).size) data.delete("selfie");
      setBusy(true); setError(""); setOutput(undefined);
      try {
        const response = await fetch(API_URL + "/api/v1/laboratorio/documento", {method:"POST",body:data});
        const result = await response.json();
        if (!response.ok) throw new Error(result.detalhe ?? "Documento indisponível.");
        setOutput(result);
      } catch (failure) {setError(String(failure));}
      finally {setBusy(false);}
    }}>
      <label className="grid gap-1">Documento
        <input type="file" name="file" accept="image/jpeg,image/png,image/webp" capture="environment" required /></label>
      <label className="grid gap-1">Selfie opcional
        <input type="file" name="selfie" accept="image/jpeg,image/png,image/webp" capture="user" /></label>
      <button disabled={busy} className="rounded-md bg-slate-900 p-2 text-white">{busy ? "Processando…" : "Analisar imagem"}</button>
    </form>
    {error && <p role="alert">{error}</p>}
    {output && <dl className="grid max-w-lg gap-3 rounded-xl bg-white p-5" aria-live="polite">
      <div><dt>Tipo</dt><dd>{String(output.tipo ?? "Indeterminado")}</dd></div>
      <div><dt>Idade calculada</dt><dd>{String(output.idade ?? "Inconclusiva")}</dd></div>
      <div><dt>Perspectiva</dt><dd>{output.perspectiva_corrigida ? "Corrigida" : "Imagem original"}</dd></div>
      <div><dt>Similaridade experimental</dt><dd>{String(output.similaridade ?? "Sem resultado")}</dd></div>
      <div><dt>Processamento</dt><dd>{String(output.tempo_processamento_ms)} ms</dd></div>
    </dl>}
  </section>;
}

