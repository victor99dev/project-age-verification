import { useCallback, useEffect, useRef, useState, type ChangeEvent } from "react";
import {
  ErroApiLaboratorio,
  enviarDocumentoLaboratorio,
  enviarEstimativaFacial,
  enviarProvaDeVida,
  type EvidenciasLiveness,
  type RespostaLaboratorioDocumento,
  type RespostaLaboratorioFace,
  type RespostaLaboratorioLiveness,
} from "../lib/api";
import {
  avaliarQualidadePreliminar,
  capturarFrameBlob,
  carregarModelosNavegador,
  extrairTelemetriaLandmarks,
  type QualidadePreliminar,
  type TelemetriaLandmarks,
} from "../lib/mediapipe";

type AbaLaboratorio = "face" | "liveness" | "documento";
type TipoDocumentoOpcional = "auto" | "rg" | "cin" | "cnh";

interface DesafioLiveness {
  id: "pisque" | "vire_cabeca" | "abra_boca";
  titulo: string;
  instrucao: string;
}

const DESAFIOS_LIVENESS: DesafioLiveness[] = [
  {
    id: "pisque",
    titulo: "Piscar os olhos",
    instrucao: "Olhe para a câmera e pisque naturalmente 3 vezes.",
  },
  {
    id: "vire_cabeca",
    titulo: "Movimento de cabeça",
    instrucao: "Vire levemente a cabeça para a esquerda e depois para a direita.",
  },
  {
    id: "abra_boca",
    titulo: "Expressão facial",
    instrucao: "Abra a boca uma vez e volte à posição neutra.",
  },
];

function sortearDesafio(atual?: DesafioLiveness["id"]): DesafioLiveness {
  const candidatos = DESAFIOS_LIVENESS.filter((d) => d.id !== atual);
  return candidatos[Math.floor(Math.random() * candidatos.length)] ?? DESAFIOS_LIVENESS[0];
}

export function LaboratorioPage() {
  const [aba, setAba] = useState<AbaLaboratorio>("face");

  // Estado da câmera e modelos locais
  const [cameraAtiva, setCameraAtiva] = useState(false);
  const [carregandoModelos, setCarregandoModelos] = useState(false);
  const [erroCamera, setErroCamera] = useState<string | null>(null);
  const [qualidade, setQualidade] = useState<QualidadePreliminar | null>(null);
  const [telemetria, setTelemetria] = useState<TelemetriaLandmarks | null>(null);

  // Estado Estimativa Facial
  const [enviandoFace, setEnviandoFace] = useState(false);
  const [resultadoFace, setResultadoFace] = useState<RespostaLaboratorioFace | null>(null);
  const [erroFace, setErroFace] = useState<string | null>(null);

  // Estado Prova de Vida
  const [desafio, setDesafio] = useState<DesafioLiveness>(() => sortearDesafio());
  const [capturandoLiveness, setCapturandoLiveness] = useState(false);
  const [progressoFrames, setProgressoFrames] = useState(0);
  const [piscadasDetectadas, setPiscadasDetectadas] = useState(0);
  const [resultadoLiveness, setResultadoLiveness] =
    useState<RespostaLaboratorioLiveness | null>(null);
  const [erroLiveness, setErroLiveness] = useState<string | null>(null);

  // Estado Documento (OCR)
  const [tipoDocumentoOpcional, setTipoDocumentoOpcional] =
    useState<TipoDocumentoOpcional>("auto");
  const [arquivoDocumento, setArquivoDocumento] = useState<Blob | File | null>(null);
  const [previewDocumentoUrl, setPreviewDocumentoUrl] = useState<string | null>(null);
  const [enviandoDocumento, setEnviandoDocumento] = useState(false);
  const [resultadoDocumento, setResultadoDocumento] =
    useState<RespostaLaboratorioDocumento | null>(null);
  const [erroDocumento, setErroDocumento] = useState<string | null>(null);
  const inputArquivoDocumentoRef = useRef<HTMLInputElement | null>(null);

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const ultimoOlhoFechadoRef = useRef(false);
  const modelosRef = useRef<Awaited<ReturnType<typeof carregarModelosNavegador>> | null>(null);

  // Acumulador de evidências da prova de vida (ativo apenas durante a captura de frames)
  const evidenciasCapturaRef = useRef<
    (EvidenciasLiveness & { landmarksObservados: number }) | null
  >(null);

  const pararCamera = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setCameraAtiva(false);
    setQualidade(null);
    setTelemetria(null);
  }, []);

  const iniciarCamera = useCallback(async () => {
    setErroCamera(null);
    setCarregandoModelos(true);

    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error("Este navegador não suporta acesso à câmera via getUserMedia.");
      }

      const [modelos, stream] = await Promise.all([
        carregarModelosNavegador(),
        navigator.mediaDevices.getUserMedia({
          video: {
            facingMode: "user",
            width: { ideal: 640 },
            height: { ideal: 480 },
          },
          audio: false,
        }),
      ]);

      modelosRef.current = modelos;
      streamRef.current = stream;

      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setCameraAtiva(true);
    } catch (erro) {
      pararCamera();
      const nome = erro instanceof Error ? erro.name : "";
      if (nome === "NotAllowedError" || nome === "PermissionDeniedError") {
        setErroCamera(
          "Permissão de câmera negada. Autorize o acesso à webcam no navegador e tente novamente.",
        );
      } else if (nome === "NotFoundError" || nome === "DevicesNotFoundError") {
        setErroCamera("Nenhuma câmera foi encontrada neste dispositivo.");
      } else {
        setErroCamera(
          erro instanceof Error
            ? erro.message
            : "Não foi possível inicializar a câmera ou os modelos locais.",
        );
      }
    } finally {
      setCarregandoModelos(false);
    }
  }, [pararCamera]);

  useEffect(() => {
    return () => {
      pararCamera();
    };
  }, [pararCamera]);

  useEffect(() => {
    return () => {
      if (previewDocumentoUrl) {
        URL.revokeObjectURL(previewDocumentoUrl);
      }
    };
  }, [previewDocumentoUrl]);

  // Loop de inferência leve no navegador (~4.5 fps / 220ms) para não bloquear a thread principal
  useEffect(() => {
    if (!cameraAtiva) return;

    let cancelado = false;
    let timerId: number | undefined;
    let ultimoTimestamp = -1;

    const processarFrame = () => {
      if (cancelado) return;

      const video = videoRef.current;
      const canvas = canvasRef.current;
      const modelos = modelosRef.current;

      if (video && canvas && modelos && video.readyState >= 2 && video.videoWidth > 0) {
        const agora = performance.now();
        if (agora > ultimoTimestamp) {
          ultimoTimestamp = agora;
          try {
            const detec = modelos.detector.detectForVideo(video, agora);
            const qual = avaliarQualidadePreliminar(video, detec.detections);
            setQualidade(qual);

            const landRes = modelos.landmarker.detectForVideo(video, agora);
            const tel = extrairTelemetriaLandmarks(landRes);
            setTelemetria(tel);

            if (tel) {
              const evidencias = evidenciasCapturaRef.current;
              if (tel.piscando && !ultimoOlhoFechadoRef.current) {
                setPiscadasDetectadas((prev) => prev + 1);
                if (evidencias) evidencias.piscadas += 1;
              }
              ultimoOlhoFechadoRef.current = tel.piscando;

              if (evidencias) {
                evidencias.landmarksObservados += 1;
                if (tel.bocaAberta) evidencias.boca_aberta = true;
                if (tel.desvioCentroQuadro > evidencias.desvio_horizontal) {
                  evidencias.desvio_horizontal = tel.desvioCentroQuadro;
                }
              }
            }

            // Desenha overlay do bbox
            if (canvas.width !== video.videoWidth || canvas.height !== video.videoHeight) {
              canvas.width = video.videoWidth;
              canvas.height = video.videoHeight;
            }
            const ctx = canvas.getContext("2d");
            if (ctx) {
              ctx.clearRect(0, 0, canvas.width, canvas.height);
              if (qual.bbox) {
                ctx.strokeStyle = qual.apto ? "#10b981" : "#f59e0b";
                ctx.lineWidth = 3;
                ctx.strokeRect(
                  qual.bbox.originX,
                  qual.bbox.originY,
                  qual.bbox.width,
                  qual.bbox.height,
                );
              }
            }
          } catch {
            // Ignora frame isolado se o vídeo ainda estiver estabilizando
          }
        }
      }

      if (!cancelado) {
        timerId = window.setTimeout(processarFrame, 220);
      }
    };

    timerId = window.setTimeout(processarFrame, 150);
    return () => {
      cancelado = true;
      if (timerId !== undefined) window.clearTimeout(timerId);
    };
  }, [cameraAtiva]);

  const handleCapturarEstimativa = async () => {
    const video = videoRef.current;
    if (!video || !cameraAtiva) return;

    setErroFace(null);
    setEnviandoFace(true);

    try {
      const blob = await capturarFrameBlob(video, 640);
      const resposta = await enviarEstimativaFacial(blob);
      setResultadoFace(resposta);
    } catch (erro) {
      setResultadoFace(null);
      if (erro instanceof ErroApiLaboratorio) {
        setErroFace(erro.message);
      } else {
        setErroFace("Erro inesperado ao enviar imagem para estimativa facial.");
      }
    } finally {
      setEnviandoFace(false);
    }
  };

  const handleIniciarDesafioLiveness = async () => {
    const video = videoRef.current;
    if (!video || !cameraAtiva) return;

    setErroLiveness(null);
    setResultadoLiveness(null);
    setCapturandoLiveness(true);
    setProgressoFrames(0);
    setPiscadasDetectadas(0);

    evidenciasCapturaRef.current = {
      piscadas: 0,
      boca_aberta: false,
      desvio_horizontal: 0,
      landmarksObservados: 0,
    };

    const totalFrames = 10;
    const intervaloMs = 320;
    const framesColetados: Blob[] = [];

    try {
      for (let i = 0; i < totalFrames; i += 1) {
        if (!videoRef.current || !streamRef.current) {
          throw new Error("Câmera interrompida durante a coleta do desafio.");
        }
        const frame = await capturarFrameBlob(videoRef.current, 640);
        framesColetados.push(frame);
        setProgressoFrames(i + 1);
        if (i < totalFrames - 1) {
          await new Promise((resolve) => window.setTimeout(resolve, intervaloMs));
        }
      }

      // Evidências medidas no navegador; omitidas se nenhum frame teve landmarks
      const evidencias = evidenciasCapturaRef.current;
      const evidenciasJson: string | undefined =
        evidencias && evidencias.landmarksObservados > 0
          ? JSON.stringify({
              piscadas: evidencias.piscadas,
              boca_aberta: evidencias.boca_aberta,
              desvio_horizontal: Number(evidencias.desvio_horizontal.toFixed(4)),
            })
          : undefined;

      const resposta = await enviarProvaDeVida(
        framesColetados,
        desafio.id,
        intervaloMs,
        evidenciasJson,
      );
      setResultadoLiveness(resposta);
    } catch (erro) {
      if (erro instanceof ErroApiLaboratorio) {
        setErroLiveness(erro.message);
      } else {
        setErroLiveness(
          erro instanceof Error ? erro.message : "Erro inesperado durante a prova de vida.",
        );
      }
    } finally {
      evidenciasCapturaRef.current = null;
      setCapturandoLiveness(false);
    }
  };

  const definirImagemDocumento = (origem: Blob | File | null) => {
    setErroDocumento(null);
    setResultadoDocumento(null);
    if (previewDocumentoUrl) {
      URL.revokeObjectURL(previewDocumentoUrl);
    }
    if (!origem) {
      setArquivoDocumento(null);
      setPreviewDocumentoUrl(null);
      if (inputArquivoDocumentoRef.current) {
        inputArquivoDocumentoRef.current.value = "";
      }
      return;
    }
    setArquivoDocumento(origem);
    setPreviewDocumentoUrl(URL.createObjectURL(origem));
  };

  const handleSelecionarArquivoDocumento = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    if (file.size > 8 * 1024 * 1024) {
      definirImagemDocumento(null);
      setErroDocumento("O arquivo excede o limite máximo de 8 MB.");
      return;
    }
    definirImagemDocumento(file);
  };

  const handleCapturarDocumentoWebcam = async () => {
    const video = videoRef.current;
    if (!video || !cameraAtiva) return;
    setErroDocumento(null);
    try {
      const blob = await capturarFrameBlob(video, 1280);
      definirImagemDocumento(blob);
    } catch (erro) {
      setErroDocumento(
        erro instanceof Error ? erro.message : "Falha ao capturar imagem da webcam.",
      );
    }
  };

  const handleEnviarDocumento = async () => {
    if (!arquivoDocumento) return;
    setErroDocumento(null);
    setEnviandoDocumento(true);
    try {
      const resposta = await enviarDocumentoLaboratorio(
        arquivoDocumento,
        tipoDocumentoOpcional,
      );
      setResultadoDocumento(resposta);
    } catch (erro) {
      setResultadoDocumento(null);
      if (erro instanceof ErroApiLaboratorio) {
        setErroDocumento(erro.message);
      } else {
        setErroDocumento("Erro inesperado ao enviar o documento para leitura.");
      }
    } finally {
      setEnviandoDocumento(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-900">
            Laboratório de Verificação
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Ambiente experimental para validar estimativa etária e prova de vida com modelos locais
            no navegador e inferência CPU no backend.
          </p>
        </div>

        <div
          role="tablist"
          aria-label="Ferramentas do laboratório"
          className="inline-flex rounded-xl border border-slate-200 bg-white p-1"
        >
          <button
            type="button"
            role="tab"
            aria-selected={aba === "face"}
            onClick={() => setAba("face")}
            className={`rounded-lg px-3.5 py-1.5 text-sm font-medium transition ${
              aba === "face"
                ? "bg-slate-900 text-white"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            Estimativa facial
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={aba === "liveness"}
            onClick={() => setAba("liveness")}
            className={`rounded-lg px-3.5 py-1.5 text-sm font-medium transition ${
              aba === "liveness"
                ? "bg-slate-900 text-white"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            Prova de vida
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={aba === "documento"}
            onClick={() => setAba("documento")}
            className={`rounded-lg px-3.5 py-1.5 text-sm font-medium transition ${
              aba === "documento"
                ? "bg-slate-900 text-white"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            Documento
          </button>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Coluna da webcam e pré-análise MediaPipe */}
        <section className="space-y-4 lg:col-span-7">
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span
                  className={`size-2.5 rounded-full ${
                    cameraAtiva ? "bg-emerald-500" : "bg-slate-300"
                  }`}
                />
                <span className="text-sm font-medium text-slate-800">
                  {cameraAtiva ? "Webcam ativa (MediaPipe ~4,5 fps)" : "Webcam desligada"}
                </span>
              </div>

              {!cameraAtiva ? (
                <button
                  type="button"
                  onClick={() => void iniciarCamera()}
                  disabled={carregandoModelos}
                  className="rounded-lg bg-slate-900 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50"
                >
                  {carregandoModelos ? "Carregando modelos locais…" : "Iniciar câmera"}
                </button>
              ) : (
                <button
                  type="button"
                  onClick={pararCamera}
                  disabled={capturandoLiveness || enviandoFace}
                  className="rounded-lg border border-slate-300 px-3.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                >
                  Parar câmera
                </button>
              )}
            </div>

            {erroCamera && (
              <div
                role="alert"
                className="mb-3 rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-700"
              >
                {erroCamera}
              </div>
            )}

            <div className="relative aspect-video w-full overflow-hidden rounded-xl bg-slate-950">
              <video
                ref={videoRef}
                playsInline
                muted
                className="h-full w-full -scale-x-100 object-cover"
              />
              <canvas
                ref={canvasRef}
                className="pointer-events-none absolute inset-0 h-full w-full -scale-x-100 object-cover"
              />
              {!cameraAtiva && (
                <div className="absolute inset-0 flex flex-col items-center justify-center p-6 text-center text-slate-400">
                  <p className="text-sm font-medium text-slate-200">
                    Nenhuma imagem capturada ainda
                  </p>
                  <p className="mt-1 max-w-sm text-xs">
                    Clique em &quot;Iniciar câmera&quot; para carregar o detector facial local e
                    avaliar iluminação e enquadramento.
                  </p>
                </div>
              )}
            </div>

            {/* Indicadores preliminares do navegador */}
            <div className="mt-3 grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
              <div className="rounded-lg bg-slate-50 p-2.5">
                <span className="block text-slate-500">Rostos</span>
                <span className="mt-0.5 block font-semibold text-slate-800">
                  {qualidade ? qualidade.rostosDetectados : "—"}
                </span>
              </div>
              <div className="rounded-lg bg-slate-50 p-2.5">
                <span className="block text-slate-500">Tamanho rosto</span>
                <span className="mt-0.5 block font-semibold text-slate-800">
                  {qualidade ? `${qualidade.tamanhoRostoPx} px` : "—"}
                </span>
              </div>
              <div className="rounded-lg bg-slate-50 p-2.5">
                <span className="block text-slate-500">Iluminação</span>
                <span className="mt-0.5 block font-semibold text-slate-800">
                  {qualidade ? `${qualidade.iluminacaoMedia}/255` : "—"}
                </span>
              </div>
              <div className="rounded-lg bg-slate-50 p-2.5">
                <span className="block text-slate-500">Landmarks</span>
                <span className="mt-0.5 block font-semibold text-slate-800">
                  {telemetria ? `${telemetria.totalLandmarks} pts` : "—"}
                </span>
              </div>
            </div>

            {cameraAtiva && qualidade && (
              <div
                className={`mt-3 rounded-xl border p-2.5 text-xs ${
                  qualidade.apto
                    ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                    : "border-amber-200 bg-amber-50 text-amber-800"
                }`}
              >
                {qualidade.apto
                  ? "Enquadramento e iluminação adequados para captura."
                  : qualidade.motivo}
              </div>
            )}
          </div>
        </section>

        {/* Coluna de ação e resultados reais do backend */}
        <section className="space-y-4 lg:col-span-5">
          {aba === "face" ? (
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <h2 className="text-base font-semibold text-slate-900">Estimativa facial de idade</h2>
              <p className="mt-1 text-xs text-slate-500">
                Captura um frame redimensionado (até 640px) quando o rosto está apto e envia ao
                backend para inferência ONNX em CPU.
              </p>

              <button
                type="button"
                onClick={() => void handleCapturarEstimativa()}
                disabled={!cameraAtiva || enviandoFace || !qualidade?.apto}
                className="mt-4 w-full rounded-xl bg-slate-900 px-4 py-2.5 text-sm font-medium text-white hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {enviandoFace ? "Processando estimativa no backend…" : "Capturar e estimar idade"}
              </button>

              {erroFace && (
                <div
                  role="alert"
                  className="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-700"
                >
                  <strong className="block font-semibold">Falha na estimativa</strong>
                  <span className="mt-0.5 block">{erroFace}</span>
                </div>
              )}

              {resultadoFace && (
                <div className="mt-4 space-y-3 border-t border-slate-100 pt-4">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-slate-500">Resultado</span>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        resultadoFace.resultado === "experimental"
                          ? "bg-emerald-50 text-emerald-700"
                          : "bg-amber-50 text-amber-700"
                      }`}
                    >
                      {resultadoFace.resultado}
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div className="rounded-xl bg-slate-50 p-3">
                      <span className="block text-[11px] text-slate-500">Idade estimada</span>
                      <span className="mt-0.5 block text-xl font-bold text-slate-900">
                        {resultadoFace.idade_estimada !== null
                          ? `${resultadoFace.idade_estimada.toFixed(1)} anos`
                          : "Inconclusivo"}
                      </span>
                    </div>
                    <div className="rounded-xl bg-slate-50 p-3">
                      <span className="block text-[11px] text-slate-500">Faixa etária</span>
                      <span className="mt-0.5 block text-xl font-bold text-slate-900">
                        {resultadoFace.faixa_etaria ?? "—"}
                      </span>
                    </div>
                  </div>

                  <dl className="grid grid-cols-2 gap-2 text-xs">
                    <div>
                      <dt className="text-slate-500">Modelo</dt>
                      <dd className="font-medium text-slate-800">{resultadoFace.modelo}</dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Tempo de processamento</dt>
                      <dd className="font-medium text-slate-800">
                        {resultadoFace.tempo_processamento_ms.toFixed(1)} ms
                      </dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Nitidez (backend)</dt>
                      <dd className="font-medium text-slate-800">
                        {resultadoFace.qualidade.nitidez.toFixed(1)}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Limiar configurado</dt>
                      <dd className="font-medium text-slate-800">{resultadoFace.limiar} anos</dd>
                    </div>
                  </dl>

                  {resultadoFace.motivo && (
                    <p className="rounded-lg bg-amber-50 p-2.5 text-xs text-amber-800">
                      Motivo: {resultadoFace.motivo}
                    </p>
                  )}

                  <p className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-[11px] text-slate-600">
                    <strong>Limitação:</strong> {resultadoFace.limitacao}
                  </p>
                </div>
              )}
            </div>
          ) : aba === "liveness" ? (
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h2 className="text-base font-semibold text-slate-900">
                    Prova de vida (Liveness)
                  </h2>
                  <p className="mt-1 text-xs text-slate-500">
                    Coleta sequência temporal de 10 frames com desafio ativo e análise
                    anti-spoofing no backend.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setDesafio((atual) => sortearDesafio(atual.id))}
                  disabled={capturandoLiveness}
                  className="shrink-0 rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                >
                  Trocar desafio
                </button>
              </div>

              <div className="mt-4 rounded-xl border border-indigo-200 bg-indigo-50 p-3.5">
                <span className="block text-[11px] font-semibold uppercase tracking-wide text-indigo-600">
                  Desafio ativo: {desafio.titulo}
                </span>
                <p className="mt-1 text-sm font-medium text-indigo-950">{desafio.instrucao}</p>
                {cameraAtiva && telemetria && (
                  <p className="mt-2 text-xs text-indigo-700">
                    Sinais ao vivo: piscadas ({piscadasDetectadas}) · boca{" "}
                    {telemetria.bocaAberta ? "aberta" : "fechada"} · desvio cabeça{" "}
                    {telemetria.desvioHorizontalCabeca.toFixed(2)}
                  </p>
                )}
              </div>

              <button
                type="button"
                onClick={() => void handleIniciarDesafioLiveness()}
                disabled={!cameraAtiva || capturandoLiveness}
                className="mt-4 w-full rounded-xl bg-slate-900 px-4 py-2.5 text-sm font-medium text-white hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {capturandoLiveness
                  ? `Coletando frames (${progressoFrames}/10)…`
                  : "Iniciar desafio e analisar"}
              </button>

              {erroLiveness && (
                <div
                  role="alert"
                  className="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-700"
                >
                  <strong className="block font-semibold">Falha na prova de vida</strong>
                  <span className="mt-0.5 block">{erroLiveness}</span>
                </div>
              )}

              {resultadoLiveness && (
                <div className="mt-4 space-y-3 border-t border-slate-100 pt-4">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-slate-500">Resultado</span>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        resultadoLiveness.resultado === "aprovado_experimental"
                          ? "bg-emerald-50 text-emerald-700"
                          : resultadoLiveness.resultado === "reprovado"
                            ? "bg-red-50 text-red-700"
                            : "bg-amber-50 text-amber-700"
                      }`}
                    >
                      {resultadoLiveness.resultado}
                    </span>
                  </div>

                  <dl className="grid grid-cols-2 gap-2 text-xs">
                    <div>
                      <dt className="text-slate-500">Modelo anti-spoofing</dt>
                      <dd className="font-medium text-slate-800">
                        {resultadoLiveness.anti_spoofing.modelo}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Score live</dt>
                      <dd className="font-medium text-slate-800">
                        {resultadoLiveness.anti_spoofing.score_live !== null
                          ? resultadoLiveness.anti_spoofing.score_live.toFixed(3)
                          : "—"}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Desafio concluído</dt>
                      <dd className="font-medium text-slate-800">
                        {resultadoLiveness.desafio_concluido ? "Sim" : "Não"}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Tempo de processamento</dt>
                      <dd className="font-medium text-slate-800">
                        {resultadoLiveness.tempo_processamento_ms.toFixed(1)} ms
                      </dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Piscadas / frames úteis</dt>
                      <dd className="font-medium text-slate-800">
                        {resultadoLiveness.analise_temporal.piscadas} /{" "}
                        {resultadoLiveness.analise_temporal.frames_uteis}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Movimento médio</dt>
                      <dd className="font-medium text-slate-800">
                        {resultadoLiveness.analise_temporal.movimento_medio.toFixed(4)}
                      </dd>
                    </div>
                  </dl>

                  {resultadoLiveness.motivo && (
                    <p className="rounded-lg bg-amber-50 p-2.5 text-xs text-amber-800">
                      Motivo: {resultadoLiveness.motivo}
                    </p>
                  )}

                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-[11px] text-slate-600">
                    <strong className="block">Limitações conhecidas:</strong>
                    <ul className="mt-1 list-disc space-y-0.5 pl-4">
                      {resultadoLiveness.limitacoes.map((lim) => (
                        <li key={lim}>{lim}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <h2 className="text-base font-semibold text-slate-900">
                Leitura documental (OCR)
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Extração de data de nascimento e cálculo de idade cronológica em CPU para RG, CIN
                e CNH sintéticos.
              </p>

              <div
                role="note"
                className="mt-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900"
              >
                Leitura documental, não autenticação: extrair texto não prova a autenticidade do
                documento. Não envie documentos reais — use documentos sintéticos ou amostras
                autorizadas.
              </div>

              <div className="mt-4 space-y-3">
                <div>
                  <label
                    htmlFor="tipo-documento-opcional"
                    className="block text-xs font-medium text-slate-700"
                  >
                    Tipo de documento (opcional)
                  </label>
                  <select
                    id="tipo-documento-opcional"
                    value={tipoDocumentoOpcional}
                    onChange={(e) =>
                      setTipoDocumentoOpcional(e.target.value as TipoDocumentoOpcional)
                    }
                    className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-slate-800"
                  >
                    <option value="auto">Detectar automaticamente (RG, CIN ou CNH)</option>
                    <option value="rg">RG</option>
                    <option value="cin">CIN</option>
                    <option value="cnh">CNH</option>
                  </select>
                </div>

                <div className="grid gap-2 sm:grid-cols-2">
                  <label className="flex cursor-pointer items-center justify-center rounded-xl border border-slate-300 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50">
                    <span>Enviar arquivo (JPEG/PNG/WebP)</span>
                    <input
                      ref={inputArquivoDocumentoRef}
                      type="file"
                      accept="image/jpeg,image/png,image/webp"
                      onChange={handleSelecionarArquivoDocumento}
                      className="sr-only"
                    />
                  </label>

                  <button
                    type="button"
                    onClick={() => void handleCapturarDocumentoWebcam()}
                    disabled={!cameraAtiva || enviandoDocumento}
                    className="rounded-xl border border-slate-300 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {cameraAtiva ? "Capturar da webcam" : "Ligue a webcam ao lado"}
                  </button>
                </div>

                {previewDocumentoUrl && (
                  <div className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-medium text-slate-700">Pré-visualização</span>
                      <button
                        type="button"
                        onClick={() => definirImagemDocumento(null)}
                        disabled={enviandoDocumento}
                        className="text-slate-500 hover:text-slate-800 disabled:opacity-50"
                      >
                        Remover
                      </button>
                    </div>
                    <img
                      src={previewDocumentoUrl}
                      alt="Pré-visualização do documento selecionado"
                      className="max-h-56 w-full rounded-lg border border-slate-200 bg-white object-contain"
                    />
                  </div>
                )}

                <button
                  type="button"
                  onClick={() => void handleEnviarDocumento()}
                  disabled={!arquivoDocumento || enviandoDocumento}
                  className="w-full rounded-xl bg-slate-900 px-4 py-2.5 text-sm font-medium text-white hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {enviandoDocumento ? "Lendo documento no backend…" : "Extrair dados do documento"}
                </button>
              </div>

              {erroDocumento && (
                <div
                  role="alert"
                  className="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-700"
                >
                  <strong className="block font-semibold">Falha na leitura documental</strong>
                  <span className="mt-0.5 block">{erroDocumento}</span>
                </div>
              )}

              {resultadoDocumento && (
                <div className="mt-4 space-y-3 border-t border-slate-100 pt-4">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-slate-500">Resultado</span>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        resultadoDocumento.resultado === "leitura_realizada"
                          ? "bg-emerald-50 text-emerald-700"
                          : "bg-amber-50 text-amber-700"
                      }`}
                    >
                      {resultadoDocumento.resultado}
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div className="rounded-xl bg-slate-50 p-3">
                      <span className="block text-[11px] text-slate-500">Tipo detectado</span>
                      <span className="mt-0.5 block text-lg font-bold uppercase text-slate-900">
                        {resultadoDocumento.tipo_documento ?? "Não identificado"}
                      </span>
                    </div>
                    <div className="rounded-xl bg-slate-50 p-3">
                      <span className="block text-[11px] text-slate-500">Idade calculada</span>
                      <span className="mt-0.5 block text-lg font-bold text-slate-900">
                        {resultadoDocumento.documento.idade_calculada !== null
                          ? `${resultadoDocumento.documento.idade_calculada} anos`
                          : "—"}
                      </span>
                    </div>
                  </div>

                  <dl className="grid grid-cols-2 gap-2 text-xs">
                    <div>
                      <dt className="text-slate-500">Data de nascimento</dt>
                      <dd className="font-medium text-slate-800">
                        {resultadoDocumento.documento.data_nascimento ?? "—"}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Confiança média OCR</dt>
                      <dd className="font-medium text-slate-800">
                        {(resultadoDocumento.documento.confianca_media * 100).toFixed(1)}%
                      </dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Documento detectado</dt>
                      <dd className="font-medium text-slate-800">
                        {resultadoDocumento.deteccao.documento_detectado ? "Sim" : "Não"}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Perspectiva corrigida</dt>
                      <dd className="font-medium text-slate-800">
                        {resultadoDocumento.deteccao.perspectiva_corrigida ? "Sim" : "Não"}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Modelo</dt>
                      <dd className="font-medium text-slate-800">{resultadoDocumento.modelo}</dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Tempo de processamento</dt>
                      <dd className="font-medium text-slate-800">
                        {resultadoDocumento.tempo_processamento_ms.toFixed(1)} ms
                      </dd>
                    </div>
                  </dl>

                  <div>
                    <span className="block text-xs font-medium text-slate-600">
                      Campos encontrados
                    </span>
                    <div className="mt-1.5 flex flex-wrap gap-1.5">
                      {Object.entries(resultadoDocumento.documento.campos_encontrados).map(
                        ([campo, presente]) => (
                          <span
                            key={campo}
                            className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${
                              presente
                                ? "bg-emerald-50 text-emerald-700"
                                : "bg-slate-100 text-slate-500"
                            }`}
                          >
                            {campo}: {presente ? "sim" : "não"}
                          </span>
                        ),
                      )}
                    </div>
                  </div>

                  {(resultadoDocumento.motivo ||
                    resultadoDocumento.documento.motivo_ilegibilidade) && (
                    <p className="rounded-lg bg-amber-50 p-2.5 text-xs text-amber-800">
                      Motivo:{" "}
                      {resultadoDocumento.motivo ??
                        resultadoDocumento.documento.motivo_ilegibilidade}
                    </p>
                  )}

                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-[11px] text-slate-600">
                    <strong>Limitação:</strong> {resultadoDocumento.limitacao}
                  </div>
                </div>
              )}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
