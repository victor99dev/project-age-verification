import type { MetodoCaptura, OpcoesWidget, ResultadoVerificacao, ResultadoWidget, SessaoVerificacao } from "@age-verification/shared-types";

export const VERSAO_WIDGET = "0.2.0";

const labels: Record<MetodoCaptura, string> = {
  documento: "Documento (RG, CIN ou CNH)", facial: "Estimativa facial", liveness: "Prova de vida",
};

function element<K extends keyof HTMLElementTagNameMap>(tag: K, text?: string) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  return node;
}

export async function montar(options: OpcoesWidget) {
  const id = options.sessionToken.split(".")[0];
  if (!/^vrf_[a-f0-9]{32}$/.test(id)) throw new Error("Token de sessão inválido.");
  const base = new URL(options.baseUrl ?? "http://localhost:8000");
  if (base.protocol !== "https:" && !["localhost", "127.0.0.1"].includes(base.hostname))
    throw new Error("A API deve usar HTTPS.");
  const endpoint = base.origin + "/api/v1/verificacoes/" + id;
  async function request<T>(suffix = "", body?: FormData | true): Promise<T> {
    const response = await fetch(endpoint + suffix, {
      method: body ? "POST" : "GET", body: body === true ? undefined : body,
      redirect: "error", cache: "no-store",
      headers: { Authorization: "Bearer " + options.sessionToken },
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.detalhe ?? error.detail ?? "Falha ao consultar a verificação.");
    }
    return response.json() as Promise<T>;
  }

  const dialog = element("dialog");
  dialog.style.cssText = "width:min(34rem,90vw);max-height:90vh;overflow:auto;padding:1.5rem;border:1px solid #cbd5e1;border-radius:1rem;color:#12263a;background:#fff;font:16px/1.45 system-ui;";
  const heading = element("h2", "Verificação experimental");
  heading.id = "age-verification-" + id;
  dialog.setAttribute("aria-labelledby", heading.id);
  const privacy = element("p", "Use documentos sintéticos. A captura é processada temporariamente. A leitura não autentica o documento.");
  const notice = element("p");
  notice.setAttribute("role", "status");
  const controls = element("div");
  controls.style.cssText = "display:grid;gap:.7rem";
  const method = element("select");
  method.setAttribute("aria-label", "Método");
  const file = element("input");
  file.type = "file";
  file.accept = "image/jpeg,image/png,image/webp";
  file.setAttribute("aria-label", "Imagem de RG, CIN ou CNH");
  const selfie = element("input");
  selfie.type = "file";
  selfie.accept = file.accept;
  selfie.setAttribute("aria-label", "Selfie opcional");
  const selfieLabel = element("label", "Selfie para comparação (opcional) ");
  selfieLabel.append(selfie);
  const preview = element("video");
  preview.autoplay = true;
  preview.muted = true;
  preview.playsInline = true;
  preview.hidden = true;
  preview.style.cssText = "width:100%;max-height:240px;background:#0f172a;";
  let stream: MediaStream | undefined;
  let captured: Blob | undefined;
  let done = false;
  let busy = false;
  let faceCaptured = false;

  function stopCamera() {
    stream?.getTracks().forEach((track) => track.stop());
    stream = undefined;
    preview.srcObject = null;
    preview.hidden = true;
  }
  function complete(result: ResultadoWidget) {
    if (done) return;
    done = true;
    stopCamera();
    file.value = selfie.value = "";
    captured = undefined;
    dialog.close();
    dialog.remove();
    options.onComplete?.(result);
  }
  function finish(result: ResultadoVerificacao) {
    complete({ ok: result.thresholdMet, result,
      reason: result.status === "expired" ? "expired" :
              result.status === "cancelled" ? "cancelled" : undefined });
  }
  function action(label: string, run: () => Promise<void>) {
    const button = element("button", label);
    button.type = "button";
    button.style.cssText = "padding:.55rem .8rem;background:#134e7a;color:white;border:0;border-radius:.35rem;cursor:pointer";
    button.onclick = async () => {
      if (busy || done) return;
      busy = true;
      button.disabled = true;
      method.disabled = true;
      try { await run(); }
      catch (error) { if (!done) notice.textContent = error instanceof Error ? error.message : "Falha na verificação."; }
      finally { busy = false; button.disabled = false; method.disabled = false; }
    };
    return button;
  }
  function frame() {
    if (!preview.videoWidth) throw new Error("Aguarde a imagem da câmera.");
    const canvas = element("canvas");
    const scale = Math.min(1, (method.value === "documento" ? 1400 : 640) / preview.videoWidth);
    canvas.width = Math.round(preview.videoWidth * scale);
    canvas.height = Math.round(preview.videoHeight * scale);
    canvas.getContext("2d")?.drawImage(preview, 0, 0, canvas.width, canvas.height);
    return new Promise<Blob>((resolve, reject) => canvas.toBlob(
      (blob) => blob ? resolve(blob) : reject(new Error("Falha ao capturar imagem.")), "image/jpeg", .92));
  }

  dialog.append(heading, privacy, notice, controls);
  document.body.append(dialog);
  dialog.showModal();
  dialog.addEventListener("cancel", (event) => event.preventDefault());
  const close = action("Cancelar", async () => {
    try { finish(await request<ResultadoVerificacao>("/cancelar", true)); }
    catch { complete({ ok: false, reason: "cancelled" }); }
  });
  controls.append(close);
  try {
    const session = await request<SessaoVerificacao>();
    if (done) return;
    if (session.status !== "pending") { finish(await request<ResultadoVerificacao>("/resultado")); return; }
    for (const available of session.allowedMethods.filter((item) => item !== "liveness")) {
      const option = element("option", labels[available]);
      option.value = available;
      method.append(option);
    }
    const camera = action("Abrir câmera", async () => {
      stopCamera();
      if (!navigator.mediaDevices) throw new Error("Câmera indisponível neste endereço.");
      stream = await navigator.mediaDevices.getUserMedia({video: {facingMode:
        method.value === "documento" ? {ideal: "environment"} : "user"}, audio: false});
      preview.srcObject = stream;
      preview.hidden = false;
      await preview.play();
    });
    const capture = action("Capturar documento", async () => {
      captured = await frame();
      stopCamera();
      notice.textContent = "Imagem capturada. Envie para análise.";
    });
    const submit = action("Processar e concluir", async () => {
      notice.textContent = "Processando a captura…";
      const data = new FormData();
      if (method.value === "documento") {
        const document = file.files?.[0] ?? captured;
        if (!document) throw new Error("Envie uma imagem ou capture o documento.");
        data.set("file", document, "documento.jpg");
        if (selfie.files?.[0]) data.set("selfie", selfie.files[0], "selfie.jpg");
        await request("/documento", data);
      } else {
        if (!faceCaptured) {
          data.set("file", await frame(), "face.jpg");
          await request("/face", data);
          faceCaptured = true;
          if (session.allowedMethods.includes("liveness")) {
            notice.textContent = "Clique em continuar e vire levemente a cabeça durante a captura.";
            submit.textContent = "Continuar prova de vida";
            return;
          }
        } else if (session.allowedMethods.includes("liveness")) {
          data.set("desafio", "vire_cabeca");
          for (let i = 0; i < 10; i++) {
            data.append("frames", await frame(), "quadro.jpg");
            await new Promise((resolve) => setTimeout(resolve, 220));
          }
          await request("/liveness", data);
        }
      }
      finish(await request<ResultadoVerificacao>("/finalizar", true));
    });
    method.onchange = () => {
      stopCamera();
      captured = undefined;
      faceCaptured = false;
      const document = method.value === "documento";
      file.hidden = selfieLabel.hidden = capture.hidden = !document;
      submit.textContent = "Processar e concluir";
      notice.textContent = document ? "Fotografe o documento inteiro, com boa luz." : "Centralize o rosto.";
    };
    if (!method.options.length) throw new Error("Não há método de aferição etária habilitado.");
    method.onchange(new Event("change"));
    controls.replaceChildren(method, file, selfieLabel, preview, camera, capture, submit, close);
  } catch (error) {
    complete({ ok: false, reason: "error" });
    throw error;
  }
}

export default { VERSAO_WIDGET, montar };

