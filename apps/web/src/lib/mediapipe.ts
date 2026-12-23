import {
  FaceDetector,
  FaceLandmarker,
  FilesetResolver,
  type Detection,
  type FaceLandmarkerResult,
} from "@mediapipe/tasks-vision";

export interface QualidadePreliminar {
  apto: boolean;
  rostosDetectados: number;
  tamanhoRostoPx: number;
  iluminacaoMedia: number;
  centralizado: boolean;
  motivo: string | null;
  bbox: {
    originX: number;
    originY: number;
    width: number;
    height: number;
  } | null;
}

export interface TelemetriaLandmarks {
  piscando: boolean;
  bocaAberta: boolean;
  desvioHorizontalCabeca: number;
  /** Maior desvio horizontal do nariz em relação ao centro do quadro,
   *  normalizado pela largura do rosto (fração 0..2). */
  desvioCentroQuadro: number;
  totalLandmarks: number;
}

interface ModelosVisao {
  detector: FaceDetector;
  landmarker: FaceLandmarker;
}

let promessaModelos: Promise<ModelosVisao> | null = null;
let canvasIluminacao: HTMLCanvasElement | null = null;

/**
 * Carrega FaceDetector e FaceLandmarker usando exclusivamente arquivos locais
 * em /wasm e /models (sem chamadas a CDNs externos em runtime).
 */
export function carregarModelosNavegador(): Promise<ModelosVisao> {
  if (!promessaModelos) {
    promessaModelos = (async () => {
      const vision = await FilesetResolver.forVisionTasks("/wasm");
      const [detector, landmarker] = await Promise.all([
        FaceDetector.createFromOptions(vision, {
          baseOptions: {
            modelAssetPath: "/models/blaze_face_short_range.tflite",
            delegate: "CPU",
          },
          runningMode: "VIDEO",
          minDetectionConfidence: 0.55,
        }),
        FaceLandmarker.createFromOptions(vision, {
          baseOptions: {
            modelAssetPath: "/models/face_landmarker.task",
            delegate: "CPU",
          },
          runningMode: "VIDEO",
          numFaces: 2,
          outputFaceBlendshapes: true,
          minFaceDetectionConfidence: 0.5,
          minTrackingConfidence: 0.5,
        }),
      ]);
      return { detector, landmarker };
    })().catch((erro) => {
      promessaModelos = null;
      throw erro;
    });
  }
  return promessaModelos;
}

function calcularIluminacaoMedia(video: HTMLVideoElement): number {
  if (!canvasIluminacao) {
    canvasIluminacao = document.createElement("canvas");
    canvasIluminacao.width = 64;
    canvasIluminacao.height = 48;
  }
  const ctx = canvasIluminacao.getContext("2d", { willReadFrequently: true });
  if (!ctx) return 128;

  ctx.drawImage(video, 0, 0, 64, 48);
  const { data } = ctx.getImageData(0, 0, 64, 48);
  let somaLuma = 0;
  const totalPixels = data.length / 4;
  for (let i = 0; i < data.length; i += 4) {
    somaLuma += 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
  }
  return Math.round(somaLuma / totalPixels);
}

export function avaliarQualidadePreliminar(
  video: HTMLVideoElement,
  detections: Detection[],
): QualidadePreliminar {
  const iluminacaoMedia = calcularIluminacaoMedia(video);
  const rostosDetectados = detections.length;

  if (rostosDetectados === 0) {
    return {
      apto: false,
      rostosDetectados: 0,
      tamanhoRostoPx: 0,
      iluminacaoMedia,
      centralizado: false,
      motivo: "Nenhum rosto detectado. Posicione-se em frente à câmera.",
      bbox: null,
    };
  }

  if (rostosDetectados > 1) {
    return {
      apto: false,
      rostosDetectados,
      tamanhoRostoPx: 0,
      iluminacaoMedia,
      centralizado: false,
      motivo: "Múltiplos rostos detectados. Apenas uma pessoa deve aparecer no quadro.",
      bbox: detections[0]?.boundingBox ?? null,
    };
  }

  const bbox = detections[0].boundingBox;
  if (!bbox) {
    return {
      apto: false,
      rostosDetectados: 1,
      tamanhoRostoPx: 0,
      iluminacaoMedia,
      centralizado: false,
      motivo: "Não foi possível delimitar o rosto.",
      bbox: null,
    };
  }

  const vw = video.videoWidth || 640;
  const vh = video.videoHeight || 480;
  const tamanhoRostoPx = Math.round(Math.min(bbox.width, bbox.height));
  const tamanhoMinimo = Math.max(110, Math.round(vw * 0.18));

  const centroX = (bbox.originX + bbox.width / 2) / vw;
  const centroY = (bbox.originY + bbox.height / 2) / vh;
  const centralizado = centroX >= 0.25 && centroX <= 0.75 && centroY >= 0.2 && centroY <= 0.8;

  let motivo: string | null = null;
  if (iluminacaoMedia < 45) {
    motivo = "Ambiente muito escuro. Melhore a iluminação frontal.";
  } else if (iluminacaoMedia > 235) {
    motivo = "Excesso de brilho/estouro de luz. Evite luz direta atrás ou na câmera.";
  } else if (tamanhoRostoPx < tamanhoMinimo) {
    motivo = "Aproxime o rosto da câmera para melhorar a leitura.";
  } else if (!centralizado) {
    motivo = "Centralize o rosto na área demarcada.";
  }

  return {
    apto: motivo === null,
    rostosDetectados: 1,
    tamanhoRostoPx,
    iluminacaoMedia,
    centralizado,
    motivo,
    bbox: {
      originX: bbox.originX,
      originY: bbox.originY,
      width: bbox.width,
      height: bbox.height,
    },
  };
}

export function extrairTelemetriaLandmarks(
  resultado: FaceLandmarkerResult,
): TelemetriaLandmarks | null {
  const landmarks = resultado.faceLandmarks?.[0];
  if (!landmarks || landmarks.length === 0) return null;

  const categorias = resultado.faceBlendshapes?.[0]?.categories ?? [];
  const obterScore = (nome: string) =>
    categorias.find((c) => c.categoryName === nome)?.score ?? 0;

  const eyeBlinkLeft = obterScore("eyeBlinkLeft");
  const eyeBlinkRight = obterScore("eyeBlinkRight");
  const jawOpen = obterScore("jawOpen");

  // Nariz (1), olho esquerdo externo (33), olho direito externo (263)
  const nariz = landmarks[1];
  const olhoEsq = landmarks[33];
  const olhoDir = landmarks[263];
  let desvioHorizontalCabeca = 0;
  if (nariz && olhoEsq && olhoDir) {
    const meioOlhosX = (olhoEsq.x + olhoDir.x) / 2;
    const larguraOlhos = Math.max(0.01, Math.abs(olhoDir.x - olhoEsq.x));
    desvioHorizontalCabeca = (nariz.x - meioOlhosX) / larguraOlhos;
  }

  // Desvio do nariz em relação ao centro do quadro (0..1) normalizado pela
  // largura do rosto estimada pelos próprios landmarks (resulta em fração 0..2)
  let desvioCentroQuadro = 0;
  if (nariz) {
    let minX = nariz.x;
    let maxX = nariz.x;
    for (const ponto of landmarks) {
      if (ponto.x < minX) minX = ponto.x;
      if (ponto.x > maxX) maxX = ponto.x;
    }
    const larguraRosto = maxX - minX;
    if (larguraRosto > 0.01) {
      desvioCentroQuadro = Math.min(2, Math.abs(nariz.x - 0.5) / larguraRosto);
    }
  }

  return {
    piscando: eyeBlinkLeft > 0.45 && eyeBlinkRight > 0.45,
    bocaAberta: jawOpen > 0.35,
    desvioHorizontalCabeca,
    desvioCentroQuadro,
    totalLandmarks: landmarks.length,
  };
}

export async function capturarFrameBlob(
  video: HTMLVideoElement,
  dimensaoMaxima = 640,
): Promise<Blob> {
  const vw = video.videoWidth || 640;
  const vh = video.videoHeight || 480;
  const escala = Math.min(1, dimensaoMaxima / Math.max(vw, vh));
  const largura = Math.round(vw * escala);
  const altura = Math.round(vh * escala);

  const canvas = document.createElement("canvas");
  canvas.width = largura;
  canvas.height = altura;
  const ctx = canvas.getContext("2d");
  if (!ctx) {
    throw new Error("Contexto 2D indisponível para capturar frame.");
  }
  ctx.drawImage(video, 0, 0, largura, altura);

  return new Promise<Blob>((resolve, reject) => {
    canvas.toBlob(
      (blob) => {
        if (!blob) {
          reject(new Error("Falha ao codificar imagem JPEG."));
          return;
        }
        resolve(blob);
      },
      "image/jpeg",
      0.9,
    );
  });
}
