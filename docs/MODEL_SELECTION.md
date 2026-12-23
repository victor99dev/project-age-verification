# Seleção de Modelos e Bibliotecas — POC "Age Verification — Web"

> **Documento:** pesquisa de tecnologia (modelos/bibliotecas open source) para verificação de idade
> por webcam + documento, rodando em **CPU**, sem GPU/CUDA, sem APIs pagas, com possibilidade de
> **uso comercial futuro (SaaS B2B)**.
>
> **Data da pesquisa:** 22/12/2026 · **Responsável:** VGH Developer (pesquisa de tecnologia)
>
> **Ambiente-alvo:** Python 3.12 + `onnxruntime` (CPU) no backend; navegador com **WASM**
> (`onnxruntime-web` ou MediaPipe Tasks), **sem WebGPU obrigatório**.

---

## 0. Como ler este documento (regra de evidência)

1. **Licença do código ≠ licença dos pesos ≠ licença dos dados de treino.** Um badge MIT/Apache no
   GitHub **não** autoriza uso comercial dos pesos. Tratamos os três planos separadamente.
2. Quando a licença dos pesos **não pôde ser confirmada em fonte primária**, a célula diz
   **"verificar/ambígua"** ou **"não confirmado"** — nunca inferimos.
3. Todo número de precisão/latência citado **veio de fonte** (repositório, model card, artigo ou
   benchmark) com URL. Nenhum número foi inventado ou estimado por analogia.
4. "Disponível" não significa "autorizado": a coluna **Uso comercial** é a decisão.

**Legenda de uso comercial:** ✅ confirmado em fonte · ⚠️ verificação necessária/ambíguo · ❌ não
permitido (não-comercial) ou sem autorização.

---

## 1. Detecção facial no navegador

| Opção | Repositório oficial | Licença código | Licença dos pesos | Uso comercial | Tamanho | Entrada / saída | CPU/navegador | Manutenção | Limitações |
|---|---|---|---|---|---|---|---|---|---|
| **MediaPipe Face Detector (BlazeFace short-range)** | https://github.com/google-ai-edge/mediapipe · npm `@mediapipe/tasks-vision` | Apache-2.0 (npm + repo) | Apache-2.0 (model card BlazeFace short-range) | ✅ | `.tflite` float16; **tamanho do arquivo não confirmado** | 128×128 RGB float16 → bbox + 6 keypoints | ✅ WASM/XNNPACK, GPU opcional | ✅ ativo (docs atualizados 18/12/2026) | Otimizado para selfie curta; rostos distorridos/pequenos podem ser perdidos; telemetria do pacote precisa ser bloqueada via CSP se desejar |
| **BlazeFace full-range / sparse** | idem | Apache-2.0 | Apache-2.0 | ✅ | não confirmado | 192×192 float16 | ✅ | ✅ | Não é o padrão do task; precisa baixar variante diferente |
| **YuNet (OpenCV Zoo)** | https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet | MIT | MIT ("All files in this directory are licensed under MIT License") | ✅ | **233 kB** (ONNX) · **100 kB** (int8) | `[1,3,640,640]` BGR, sem normalização → bbox + **5 landmarks** | ✅ roda em `onnxruntime-web` (WASM) | ✅ modelo mantido (2023mar; há variante 2026may) | Exige pós-processamento próprio (12 heads de stride 8/16/32); sem suporte nativo no JS — precisa decoder |
| **face-api.js (TinyFaceDetector / SSD MobileNetV1)** | https://github.com/justadudewhohacks/face-api.js | MIT | Pesos no repo `weights/` — **não confirmado** (sem declaração explícita de licença dos pesos) | ⚠️ não confirmado | Tiny **190 kB**; SSD **5,4 MB** | não confirmado | ✅ TFJS | ❌ último release 0.22.2 (mar/2020); issues #953 e #920 perguntam se o projeto parou | Projeto essencialmente inativo; pesos de origem de terceiros (yeephycho) sem termos claros |
| **SCRFD (InsightFace)** | https://github.com/deepinsight/insightface | MIT | **Não-comercial (research only)** | ❌ | — | — | ✅ | ✅ | Bloqueado para SaaS: "public pretrained models … non-commercial academic research only" (https://www.insightface.ai/solutions/face-recognition-licensing) |
| **vladmandic/face-api / Human** | https://github.com/vladmandic/face-api | MIT | Pesos derivados do face-api.js — **não confirmado** | ⚠️ não confirmado | não confirmado | não confirmado | ✅ | ⚠️ repo **ARCHIVED** (autor indica sucessor `Human`) | Mesma incerteza de pesos; arquivado |

**Fontes desta seção:**
- Face Detector (docs oficiais, modelos BlazeFace, benchmarks): https://developers.google.com/edge/mediapipe/solutions/vision/face_detector
- Licença do SDK/pacote: https://www.npmjs.com/package/@mediapipe/tasks-vision · https://github.com/google-ai-edge/mediapipe
- Licença do modelo BlazeFace (espelho do model card oficial): https://hanetool.com/mask/vendor/mediapipe/LICENSE.txt e https://www.privacanvas.com/third-party-licenses
- YuNet: https://github.com/opencv/opencv_zoo/blob/main/models/face_detection_yunet/README.md · https://huggingface.co/opencv/face_detection_yunet (233 kB / 100 kB int8; WIDER Face 0.834 AP_easy / 0.824 AP_medium / 0.708 AP_hard)
- face-api.js: https://github.com/justadudewhohacks/face-api.js · https://www.npmjs.com/package/face-api.js · issues https://github.com/justadudewhohacks/face-api.js/issues/953 e /920
- InsightFace (não-comercial): https://www.insightface.ai/solutions/face-recognition-licensing

> **Nota de benchmark:** o único número de latência desta seção é o publicado pelo Google para
> **BlazeFace short-range: 2,94 ms (CPU) / 7,41 ms (GPU) em Pixel 6**
> (fonte: página do Face Detector acima). Não há número publicado equivalente para YuNet/face-api.js
> nesta pesquisa — **não inventado**.

---

## 2. Face landmarks no navegador

| Opção | Repositório oficial | Licença código | Licença dos pesos | Uso comercial | Tamanho | Entrada / saída | CPU/navegador | Manutenção | Limitações |
|---|---|---|---|---|---|---|---|---|---|
| **MediaPipe Face Landmarker** (recomendado) | https://github.com/google-ai-edge/mediapipe · npm `@mediapipe/tasks-vision` | Apache-2.0 | Apache-2.0 (declarado nos model cards PDF do bundle) | ✅ | **3,76 MB** (`face_landmarker.task`, float16, 3.758.596 B) | Bundle: BlazeFace 128×128 + FaceMesh V2 256×256 + Blendshape 1×146×2 → **478 landmarks 3D** + 52 blendshapes + matriz 4×4 | ✅ WASM (GPU delegate apenas se houver adaptador) | ✅ ativo | Latência em CPU de desktop **não publicada** pelo Google para este task; para POC, medir localmente |
| **MediaPipe Face Mesh (tarefas legadas / `face-landmarks-detection`)** | idem | Apache-2.0 | Apache-2.0 | ✅ | não confirmado | 468/478 pontos | ✅ | ⚠️ legado em relação ao task atual | Preferir o task `FaceLandmarker` atual |
| **YuNet (5 pontos)** | OpenCV Zoo | MIT | MIT | ✅ | 233 kB | 5 pontos (olhos, nariz, boca) | ✅ | ✅ | Só 5 pontos — suficiente para alinhamento, não para blendshapes/olhos |
| **face-api.js `faceLandmark68*`** | face-api.js | MIT | **não confirmado** | ⚠️ | shards do repo `weights/` | 68 pontos | ✅ | ❌ inativo | Mesma incerteza de licença de pesos |
| **svenflow/micro-facemesh** | https://github.com/svenflow/micro-facemesh | não verificado nesta pesquisa | não verificado | ⚠️ | 52 KB JS + pesos | 478 pontos | ❌ **exige WebGPU** | ⚠️ | Fora do escopo: premissa é WASM sem WebGPU obrigatório |

**Fontes desta seção:**
- Face Landmarker (docs oficiais, 478 pontos, 52 blendshapes, bundle de modelos): https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker
- Tamanho/licença do bundle + resumo dos model cards (BlazeFace recall 99,1% / precisão 95,1% em 17 sub-regiões ONU; Face Mesh V2 2,62% IOD MAE em 1.700 selfies): https://huggingface.co/litert-community/MediaPipe-FaceLandmarker
- Espelho do model card com SHA-256 do arquivo oficial: idem
- YuNet: links da Seção 1.

---

## 3. Estimativa de idade facial / faixa etária em ONNX (CPU)

> **Observação crítica para a POC:** os modelos de **faixa etária** mais difundidos usam os 9 bins do
> FairFace (`0-2, 3-9, 10-19, 20-29, …`). O bin `10-19` **não separa 16/17 de 18/19** — ou seja,
> **não resolve sozinho a pergunta "18+"**. Modelos de **regressão** (idade em anos) permitem limiar
> com margem de segurança, mas têm erro individual. Isso é discutido em "Decisões recomendadas".

| Opção | Repositório oficial | Licença código | Licença dos pesos | Uso comercial | Tamanho / formato | Entrada → saída | Precisão declarada (fonte) | Manutenção | Limitações |
|---|---|---|---|---|---|---|---|---|---|
| **`age-and-gender` (modelo dlib `dnn_age_predictor_v1` → ONNX)** | https://github.com/mowshon/age-and-gender · PyPI `age-and-gender` | MIT | **CC0 1.0** (dlib-models / Cydral Technology) | ✅ **confirmado** | `age-v1.onnx` **10,8 MB** fp32 (ResNet-10) · `gender-v1.onnx` 0,5 MB | recorte de rosto alinhado → idade **0–80** + confiança | Sem MAE publicado no README; autor descreve conversão bit-a-bit vs. C++ e relata ~5 ms/rosto no próprio artigo | ✅ v2.0.0 (set/2026), CI Linux/macOS/Windows, Py 3.11–3.14 | É **idade aparente**; treinado em dataset privado de ~110k imagens. **Entrada/saída confirmadas nesta POC com `onnxruntime`**: RGB float32 `[N,3,64,64]` com fórmula `(px−means)/256` (means `[122.781998, 117.000999, 104.297997]`), saída `[N,81]` softmax → idade = média ponderada `(0.25, 1..80)` |
| **`tinylens/age-classifier-small`** | https://huggingface.co/tinylens/age-classifier-small | Apache-2.0 (pesos) | Apache-2.0 (pesos) + FairFace CC BY 4.0 (dados) | ✅ | ONNX fp32 **15,3 MB**, 4,0M parâmetros | `pixel_values [N,3,224,224]` RGB 0–1 + ImageNet norm → **9 bins FairFace** | Medido pelos autores no **val FairFace (10.954 imgs): acurácia 60,82% · recall macro 56,18% · ±1 bin 97,05%**; int8 dinâmico caiu para 52,57% (só fp32 publicado) | ✅ publicado em 2026, com demo no navegador | **Bins não resolvem 18+**; model card diz explicitamente: *não usar para age verification legal*; acurácia varia por grupo racial (57,78%–64,00%) |
| **FairFace ONNX (`fairface.onnx`)** | https://github.com/yakhyo/fairface-onnx | MIT | ⚠️ **verificar/ambígua**: o README do repo diz "pesos sob CC BY 4.0", mas o próprio espelho do autor afirma que `dchen236/FairFace` **não tem arquivo LICENSE** e que a declaração CC BY 4.0 no upstream está sob o título "Data" (dataset), não dos pesos | ⚠️ | **85,2 MB** fp32 | 224×224 → 7 raças + 2 sexos + **9 faixas etárias** | Acurácia do próprio FairFace (WACV 2021) — não reaferida nesta pesquisa | ⚠️ repo pequeno (integrado ao UniFace) | Pesado para navegador; mesma limitação dos bins; licença dos pesos a confirmar com o autor antes do SaaS |
| **ViT age-gender (`onnx-community/age-gender-prediction-ONNX`)** | https://huggingface.co/onnx-community/age-gender-prediction-ONNX | Apache-2.0 (declarado no model card) | ⚠️ **verificar/ambígua**: card diz "Apache 2.0, commercial use permitted", mas o modelo é fine-tune de ViT-Base em **UTKFace** (dataset de uso não-comercial) | ⚠️ | ViT-Base, 86,8M parâmetros | 224×224 → idade (regressão) + sexo | Autor relata **MAE 4,5 anos** e **94,3% acurácia de sexo** em UTKFace, ~50 ms/imagen CPU | ⚠️ conversão automática no Hub | Pesado; dados de treino com restrição → risco jurídico mesmo com card Apache |
| **`dima806/fairface_age_image_detection`** | https://huggingface.co/dima806/fairface_age_image_detection | Apache-2.0 (declarado) | ⚠️ mesma ambiguidade do FairFace (treino em FairFace) | ⚠️ | ViT-Base ~85,8M | 224×224 → 9 faixas | Autor relata acurácia 59,14% no val FairFace | ⚠️ | Idem bins; idem licença de dados |
| **`yakhyo/age-gender-estimation` (yu4u)** | https://github.com/yu4u/age-gender-estimation | MIT | ❌ **não-comercial**: o README diz literalmente que os modelos pré-treinos são "restricted … available for academic research purpose only" (IMDB-WIKI) | ❌ | `.hdf5` (não ONNX nativo) | — | — | ❌ último commit relevante antigo | Não usar no SaaS |
| **FAHR-FaceAge** | https://github.com/AIM-Harvard/FAHR-Face | Apache-2.0 (código) | ❌ **CC BY-NC-SA 4.0** (pesos) | ❌ | `.pth` | rosto alinhado → idade contínua | Artigo Lancet Digital Health (2026) | ✅ ativo | Pesos não-comerciais; exige alinhamento prévio |
| **FaceAge (`imbcmdth/faceage-onnx`)** | https://huggingface.co/imbcmdth/faceage-onnx | Apache-2.0 | ⚠️ Apache-2.0 + **DINOv3 License** do backbone Meta que viaja no derivado | ⚠️ | **611,9 MB** fp16 (fp32: 1,2 GB) | 224×224 → `age_logits[100]` (CORAL) + sexo | Autor relata MAE 3,56 anos (LAGENDA) | ⚠️ | **Inviable para CPU leve/navegador**; licença do backbone a considerar |
| **UniFace `age_gender.onnx`** | https://github.com/yakhyo/uniface · https://huggingface.co/yakhyo/uniface-weights | MIT | ❌ **não-comercial** (InsightFace) | ❌ | 1,32 MB | bbox → sexo + idade | — | ✅ | O mais leve, mas bloqueado: tabela de licenças do próprio espelho lista `age_gender` como *Non-commercial research only* |
| **SeetaFace6 `age_predictor.csta`** | https://github.com/seetafaceengine/SeetaFace6 | "Other" (GitHub) — README declara "gratuito para uso comercial" | ⚠️ **verificar**: README diz uso comercial gratuito, mas não há SPDX claro; formato **`.csta` (TenniS)**, não ONNX | ⚠️ | não confirmado | — | — | ⚠️ 41 issues abertos | Exige runtime próprio; não entra em `onnxruntime` sem conversão |

**Fontes desta seção:**
- dlib-models **CC0** (idade/gênero de Cydral): https://github.com/davisking/dlib-models/blob/master/LICENSE e https://github.com/davisking/dlib-models (README: "dnn_age_predictor_v1 … licensed under the Creative Commons Zero v1.0 Universal")
- `age-and-gender` (MIT, modelos CC0, ONNX 10,8 MB): https://github.com/mowshon/age-and-gender · https://pypi.org/project/age-and-gender/ · https://medium.com/@mowshon/age-and-gender-detection-in-python-with-retinaface-and-onnx-5-ms-per-face-53dcfae59793
- tinylens: https://huggingface.co/tinylens/age-classifier-small
- FairFace (ambiguidade): https://github.com/yakhyo/fairface-onnx · https://huggingface.co/yakhyo/uniface-weights · https://huggingface.co/yakhyo/uniface-weights/blob/main/fairface.onnx (85,2 MB)
- yu4u (não-comercial): https://github.com/yu4u/age-gender-estimation
- FAHR-Face: https://github.com/AIM-Harvard/FAHR-Face
- FaceAge: https://huggingface.co/imbcmdth/faceage-onnx
- InsightFace não-comercial: https://www.insightface.ai/solutions/face-recognition-licensing
- SeetaFace6: https://github.com/seetafaceengine/SeetaFace6

---

## 4. Facial anti-spoofing / liveness leve em ONNX (CPU)

| Opção | Repositório oficial | Licença código | Licença dos pesos | Uso comercial | Tamanho | Entrada / saída | Desempenho declarado (fonte) | Manutenção | Limitações |
|---|---|---|---|---|---|---|---|---|---|
| **Silent-Face MiniFASNet (V2 + V1SE)** — *recomendado* | https://github.com/minivision-ai/Silent-Face-Anti-Spoofing | Apache-2.0 (LICENSE: *Copyright 2020 Minivision*) | ✅ **Apache-2.0**, pesos `.pth` versionados **dentro do repositório** (`resources/anti_spoof_models/`) | ✅ (com ressalva do dado de treino, abaixo) | `2.7_80x80_MiniFASNetV2.pth` **3.299.885 B**; conversão ONNX **1.744.116 B** | crop 80×80 BGR **float32 0–255 (sem `/255`)** → softmax `[print, live, replay]` com **classe 1 = real** (crop 2,7× p/ V2 e 4,0× p/ V1SE) — ver nota de validação abaixo | README do projeto: MiniFASNet 0,435M params / 0,081 GFLOPs; modelo open APK **20 ms, TPR 97,8% @ FPR 1e-5** (números do próprio projeto) | ❌ upstream parado desde **ago/2020** (53 issues abertos) | ⚠️ **issue #150 (nov/2026) perguntando sobre dado de treino e uso comercial segue SEM resposta** — tratar dado de treino como não confirmado; treinado para print/replay, **não** para máscara 3D/deepfake |
| **Conversões ONNX do Silent-Face** (mesmos pesos) | https://huggingface.co/garciafido/minifasnet-v2-anti-spoofing-onnx · https://github.com/QingHeYang/Silent-Face-Anti-Spoofing-onnx · https://github.com/yakhyo/face-anti-spoofing | Apache-2.0 | Apache-2.0 (mesmos pesos upstream, bit-a-bit) | ✅ | 1.744.116 B (V2 ONNX, opset 11) | idem | — | ⚠️ projetos pequenos | Converter é trivial; manter SHA-256 do upstream |
| **`facenox/face-antispoof-onnx`** | https://github.com/facenox/face-antispoof-onnx | Apache-2.0 | ✅ Apache-2.0 (pesos de treino do próprio autor) | ✅ | **1,82 MB** · **600 KB** (INT8) | 128×128 RGB → Real/Spoof | Autor relata **98,20% de acurácia e ROC-AUC 0,9984** em CelebA-Spoof (70k+) | ✅ repo novo (dez/2025), 288★ | Binário (2 classes) — perde a granularidade print vs. replay; números auto-reportados |
| **SeetaFace6 `fas_first` + `fas_second`** | https://github.com/SeetaFace6Open/index | "Other" — README declara uso comercial gratuito | ⚠️ **verificar**: não há SPDX claro; formatos `.csta` | ⚠️ | não confirmado | — | go-onnxface relata comportamento **mais agressivo** (mais FPR e mais rejeição de reais) | ⚠️ | Não é ONNX; exige runtime TenniS |
| **SiW / SiW-M / SiW-Mv2 (MD-FAS)** | https://github.com/CHELSEA234/Multi-domain-learning-FAS | não confirmado | ❌ **dataset sob DRA de pesquisa** ("for research purposes", assinado e enviado por e-mail) | ❌/⚠️ | — | — | — | ⚠️ | Pesos derivados desses datasets **não confirmados** para uso comercial; não usar como base do SaaS |
| **MiniXception** | — | — | **não confirmado nesta pesquisa** (sem fonte primária com termos de pesos localizada) | ⚠️ | — | — | — | — | Não recomendado até obter fonte/licença |

> **Validação empírica desta POC (22/12/2026):** o pré-processamento acima foi confirmado contra
> as amostras oficiais do autor (`images/sample/image_T1.jpg` real, `image_F1.jpg` impresso,
> `image_F2.jpg` tela — com os scores publicados nos respectivos `*_result.jpg`):
> entrada **BGR float32 0–255 sem `/255`** e **classe 1 = real** (o `test.py` oficial usa
> `label == 1 → RealFace`). O README do espelho ONNX no Hugging Face afirma `/255`, mas com
> `/255` o modelo **satura**: rosto real, impresso, tela, ruído puro e zeros produzem logits
> praticamente idênticos. Com 0–255, os três casos se separam como no teste do autor
> (T1 → 0,9998 · F1 → 0,018 · F2 → reprovado). Implementação:
> `apps/api/src/infrastructure/ia/anti_spoofing.py`.

**Fontes desta seção:**
- Silent-Face (repo, LICENSE Apache-2.0, pesos no repo, métricas): https://github.com/minivision-ai/Silent-Face-Anti-Spoofing · https://github.com/minivision-ai/Silent-Face-Anti-Spoofing/blob/master/resources/anti_spoof_models/2.7_80x80_MiniFASNetV2.pth · https://github.com/minivision-ai/Silent-Face-Anti-Spoofing/blob/master/LICENSE
- Issue sem resposta sobre uso comercial/dado de treino: https://github.com/minivision-ai/Silent-Face-Anti-Spoofing/issues/150
- ONNX bit-a-bit + SHA-256 + pré-processamento: https://huggingface.co/garciafido/minifasnet-v2-anti-spoofing-onnx
- facenox: https://github.com/facenox/face-antispoof-onnx
- SeetaFace6: https://github.com/seetafaceengine/SeetaFace6 · https://github.com/SeetaFace6Open/index
- SiW-Mv2 (DRA de pesquisa): https://github.com/CHELSEA234/Multi-domain-learning-FAS
- Tabela de licenças por modelo (MiniFASNet = Apache-2.0): https://huggingface.co/yakhyo/uniface-weights

---

## 5. OCR de documentos (RG / CIN / CNH brasileiros)

### 5.1 Evidência de acurácia em documentos de identidade brasileiros

Benchmark **"Reading Brazil" (ENIAC 2026)** — 50 documentos de identidade (25 CNH + 25 RG,
dataset BID), métrica **FVR** (field-value recall), pipeline clássico medido **em CPU**
(Ryzen 7 9700X):

| Motor | FVR em documentos de identidade BR |
|---|---|
| Surya | **0,921** |
| RapidOCR | **0,870** |
| PaddleOCR | 0,779 |
| docTR | 0,779 |
| EasyOCR | **0,486** |
| Tesseract | **0,240** |

Latência mediana por página de identidade: **0,17 s (Tesseract) até 19,8 s (dots.ocr)** —
pipeline clássico cronometrado em **CPU**. (Fonte: https://reading-brazil.github.io/ ·
repositório https://github.com/CristhianKapelinski/ocr-ptbr-benchmark · DOI https://doi.org/10.5753/eniac.2026.31378)

> Conclusão do próprio benchmark: *"the collapse sits in the legacy classical engines"* — Tesseract e
> EasyOCR **quebram em fotos de documento de identidade**; os motores modernos (Surya, RapidOCR,
> PaddleOCR) seguem. Os autores também alertam: mesmo o melhor motor deixa **~1 campo em 12 por ler**.

Segundo estudo independente (tese, 2025, cartões de identidade):

| Motor | Tempo médio/imagem | Campos corretos | Cartões 100% corretos |
|---|---|---|---|
| Tesseract | 0,45 s | 36,47% | 24,04% |
| EasyOCR | 7,28 s | 80,71% | 57,38% |
| PaddleOCR | 1,86 s | **93,35%** | **82,51%** |
| PaddleOCR + EasyOCR combinados | — | 95,30% | 87,43% |

(Fonte: https://doi.org/10.34726/hss.2025.123675)

### 5.2 Comparativo de licenças, tamanho e viabilidade

| Opção | Repositório oficial | Licença código | Licença dos pesos | Uso comercial | Tamanho | CPU / latência | Viabilidade RG/CIN/CNH | Manutenção |
|---|---|---|---|---|---|---|---|---|
| **RapidOCR** (PP-OCRv4/v5/v6 em ONNX) | https://github.com/RapidAI/RapidOCR | Apache-2.0 | ✅ **Apache-2.0** — `MODEL_LICENSES.md` declara Apache-2.0 para **todos** os modelos registrados, incluindo conversões ONNX | ✅ | rec PP-OCRv5 mobile ~**16,6 MB**; det ~4,8 MB; cls ~585 kB (~22 MB totais) | ONNX Runtime CPU; benchmark do autor: **0,93–1,26 s/página** (Apple M2) e 0,0174 s de rec ONNX vs 0,0778 s em Paddle (CPU) | ✅ FVR **0,870** em IDs BR | ✅ v3.10.0 (out/2026) |
| **PaddleOCR (PP-OCRv5)** | https://github.com/PaddlePaddle/PaddleOCR | Apache-2.0 | ✅ **Apache-2.0** (card dos modelos no HF; mantenedor respondeu na issue #15985: "PaddleOCR项目遵循Apache 2.0协议，可以商用") | ✅ | ~22 MB (det+cls+rec mobile) | CPU ~1,75–1,93 s/página (comparação do próprio RapidOCR); blog terceiro: 0,8–1,2 s/imagem | ✅ FVR **0,779** em IDs BR | ✅ v3.8.0 (dez/2026) |
| **Tesseract + tesseract.js** | https://github.com/tesseract-ocr/tesseract · https://github.com/naptha/tesseract.js | Apache-2.0 (engine, JS e **tessdata/tessdata_fast**) | ✅ Apache-2.0 ("All data in the repository are licensed under the Apache-2.0 License") | ✅ | tesseract.js v5.1.1 descompactado **1,46 MB**; traineddata **não confirmado** | ✅ rápido: **0,17 s/página** (CPU, ENIAC) e 0,45 s/imagem (tese) | ❌ **FVR 0,240** em IDs BR; 36,5% de campos em teste de cartões — ruim em foto de documento | ✅ tesseract.js **v7.0.0** (dez/2025) |
| **EasyOCR** | https://github.com/JaidedAI/EasyOCR | Apache-2.0 | ⚠️ **não confirmado** — README não declara licença dos pesos de detecção/reconhecimento (terceiros apontam "Not stated") | ⚠️ | não confirmado | ❌ **7,28 s/imagem** (CPU, tese) | ⚠️ FVR **0,486** em IDs BR | ⚠️ v1.7.2 (set/2024), 477 issues abertos |
| **Surya** | não localizado repositório oficial licenciado nesta pesquisa | — | **não confirmado** | ⚠️ | — | — | ✅ melhor FVR do benchmark (0,921) | — |
| **OCR no navegador (PaddleOCR.js / transformers.js)** | — | — | não verificado | ⚠️ | — | ❌ muito lento em CPU/WASM para documento inteiro | não avaliado | — |

**Fontes desta seção:**
- RapidOCR licença de código **e de modelos**: https://github.com/RapidAI/RapidOCR · https://github.com/RapidAI/RapidOCR/blob/main/python/MODEL_LICENSES.md
- RapidOCR vs PaddleOCR (CPU, latência e métricas): https://rapidai.github.io/RapidOCRDocs/latest/en/blog/2026/02/06/rapidocr-vs-paddleocr/ · https://rapidai.github.io/RapidOCRDocs/main/en/model_list/
- PaddleOCR licença: https://github.com/PaddlePaddle/PaddleOCR/blob/main/LICENSE · issue https://github.com/PaddlePaddle/PaddleOCR/issues/15985 · discussion https://github.com/PaddlePaddle/PaddleOCR/discussions/18517
- Tesseract + tessdata: https://github.com/tesseract-ocr/tessdoc · https://github.com/tesseract-ocr/tessdata_fast · https://github.com/tesseract-ocr/tessdata_fast/blob/master/LICENSE
- tesseract.js: https://github.com/naptha/tesseract.js · https://www.npmjs.com/package/tesseract.js
- EasyOCR: https://github.com/JaidedAI/EasyOCR (badge Apache-2.0 = código)
- Tamanhos ONNX PP-OCRv5: https://wcowin.work/develop/Mac-development/PP-OCRv5-Guide/ · https://subtitld.org/addons/ppocr
- Benchmarks BR: https://reading-brazil.github.io/ · https://github.com/CristhianKapelinski/ocr-ptbr-benchmark · https://doi.org/10.34726/hss.2025.123675 · https://doi.org/10.5753/semish.2025.7349 (Tesseract 72,4% F1 vs TrOCR Large 96,4% em campos da CNH/BID)

---

## 6. Comparação facial experimental (MobileFaceNet / FaceNet leves)

| Opção | Repositório oficial | Licença código | Licença dos pesos | Uso comercial | Tamanho | Entrada → saída | Observação |
|---|---|---|---|---|---|---|---|
| **SFace (OpenCV Zoo)** — MobileFaceNet 128-d | https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface | MIT | ⚠️ **verificar/ambígua**: rotulado Apache-2.0 no diretório, mas **duas issues abertas sem resposta** sobre dado de treino e autorização comercial (#313, #318) | ⚠️ | **38,7 MB** (38.696.353 B) | 112×112 RGB 0–255 → embedding 128-d (L2) | Melhor candidato, **condicionado a confirmação da upstream** |
| **InsightFace `w600k_mbf` (MobileFaceNet/ArcFace)** | https://github.com/deepinsight/insightface | MIT | ❌ **não-comercial** ("non-commercial academic research only"; licença comercial é paga) | ❌ | 13,6 MB (13.616.099 B) | 112×112 → 512-d | LFW 99,70% (não usar no SaaS sem licença paga) |
| **AuraFace-v1 (fal.ai)** | https://huggingface.co/fal/AuraFace-v1 | — | ✅ **Apache-2.0** (pesos) | ✅ | **261 MB** | — | Licença limpa, mas **peso demais** para CPU leve/navegador |
| **Hailo Model Zoo `arcface_mobilefacenet`** | https://github.com/hailo-ai/hailo_model_zoo | MIT (repo) | ⚠️ **verificar por modelo**: Hailo afirma em fórum oficial que "most models are not owned by Hailo … check the model's owner" e que a licença aparece ao lado de cada modelo na página deles; DeGirum documenta MIT para este ONNX | ⚠️ | não confirmado | 112×112 → 512-d | Depende da página de modelo do Hailo |
| **FaceNet (davidsandberg / facenet-pytorch)** | https://github.com/davidsandberg/facenet | MIT | ⚠️ **verificar/ambígua**: pesos treinados em CASIA-WebFace/VGGFace2; espelho no HF avisa explicitamente que "Selecting FaceNet or reading an MIT badge does not establish unconditional commercial clearance" | ⚠️ | ~90 MB (não confirmado) | 112×112 → 128/512-d | Issue #239 do facenet-pytorch (2024) pedindo confirmação comercial segue aberta |
| **face-api.js `faceRecognitionNet`** | https://github.com/justadudewhohacks/face-api.js | MIT | **não confirmado** | ⚠️ | shards no repo | 150×150 → 128-d | Projeto inativo |
| **SeetaFace6 `face_recognizer_light` (MobileFaceNet 512-d)** | https://github.com/seetafaceengine/SeetaFace6 | "Other"; README declara uso comercial gratuito | ⚠️ **verificar** (sem SPDX) | ⚠️ | não confirmado | — | Formato `.csta` |

**Fontes desta seção:**
- SFace: https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface · issues https://github.com/opencv/opencv_zoo/issues/313 e https://github.com/opencv/opencv_zoo/issues/318 · espelho com tamanho: https://huggingface.co/ipsilondev/face-recon-commercial
- InsightFace: https://www.insightface.ai/solutions/face-recognition-licensing · https://www.insightface.ai/solutions/person-analysis
- AuraFace: https://www.libreyolo.com/docs/models/librefacerec
- Hailo: https://github.com/hailo-ai/hailo_model_zoo/blob/master/LICENSE · https://community.hailo.ai/t/license-hailo-zoo-models/18745
- FaceNet: https://github.com/davidsandberg/facenet · https://huggingface.co/py-feat/facenet · https://github.com/timesler/facenet-pytorch/issues/239
- SeetaFace6: https://github.com/seetafaceengine/SeetaFace6

---

## 7. Inferência ONNX Runtime — Web (WASM) e CPU (Python)

| Pacote | Repositório | Versão estável na data | Licença | Suporte Python 3.12 / CPU / WASM | Observações |
|---|---|---|---|---|---|
| **`onnxruntime` (Python, CPU)** | https://github.com/microsoft/onnxruntime · https://pypi.org/project/onnxruntime/ | **1.32.0** (13/11/2026) | **MIT** | ✅ `requires_python >=3.11`; classifiers3.11–3.14 → **3.12 compatível**; `pip install onnxruntime` = build CPU | 1.32.0 reintegra ONNX 1.23.2 (opset 28). Existe CVE antiga de path traversal corrigida a partir da **1.24.1** → usar ≥1.24.1 |
| **`onnxruntime-web` (navegador, WASM)** | https://github.com/microsoft/onnxruntime · https://www.npmjs.com/package/onnxruntime-web | **1.31.1** (npm) | **MIT** | ✅ WASM (CPU) em Chrome/Edge/Firefox/Safari; **WebGPU opcional** | Binário principal `ort-wasm-simd-threaded.wasm` (SIMD + multithread). **Multithread exige `crossOriginIsolated`** (headers `Cross-Origin-Opener-Policy: same-origin` e `Cross-Origin-Embedder-Policy: require-corp`); sem isso, cai para 1 thread automaticamente. WebGL está em manutenção |
| **`@mediapipe/tasks-vision`** (alternativa ao ORT no navegador) | https://github.com/google-ai-edge/mediapipe | 0.10.x / 1.x (npm) | **Apache-2.0** | ✅ WASM; GPU opcional | Só roda modelos TFLite `.task`, não ONNX — usar **ou** ORT **ou** MediaPipe, dependendo do modelo |

**Fontes desta seção:**
- PyPI/versões: https://pypi.org/project/onnxruntime/ · https://github.com/microsoft/onnxruntime/releases
- npm/versões: https://www.npmjs.com/package/onnxruntime-web
- Multithread/COOP-COEP: https://onnxruntime.ai/docs/tutorials/web/env-flags-and-session-options.html · https://onnxruntime.ai/docs/tutorials/web/performance-diagnosis.html · https://onnxruntime.ai/docs/tutorials/web/deploy.html
- CVE (fix ≥1.24.1): https://security.snyk.io/package/pip/onnxruntime/1.23.0

---

## 8. Decisões recomendadas para a POC

| # | Categoria | **Escolha concreta** | Por quê | Alternativa se falhar |
|---|---|---|---|---|
| 1 | Detecção facial (navegador) | **MediaPipe Face Detector — BlazeFace short-range** via `@mediapipe/tasks-vision` | Código **e** pesos Apache-2.0 confirmados, ativamente mantido, 6 keypoints já servem para gating, roda em WASM sem GPU | **YuNet** (MIT, 233 kB, ONNX) via `onnxruntime-web` se quisermos pipeline 100% ONNX |
| 2 | Face landmarks (navegador) | **MediaPipe Face Landmarker** (`face_landmarker.task`, 3,76 MB) | Apache-2.0 confirmado; 478 pontos + 52 blendshapes dão **alinhamento de 5 pontos** e **sinais de piscar/abertura de boca** para liveness passivo | YuNet (5 pontos) só para alinhamento básico |
| 3 | Estimativa de idade | **Servidor (Python): `age-and-gender` / `age-v1.onnx` (dlib, CC0) — regressão 0–80**<br>**Navegador (opcional): `tinylens/age-classifier-small` (Apache-2.0) como segundo sinal** | Único modelo com **licença de pesos confirmada (CC0)** e formato ONNX leve; regressão permite limiar **18/21 + margem de segurança**. O modelo de bins **não separa 16/17 de 18/19** — usado apenas como sinal secundário | Se precisar de bins estritos, validar internamente um modelo próprio (treino próprio elimina restrição de dados de terceiros) |
| 4 | Anti-spoofing / liveness | **Silent-Face MiniFASNet (V2 + V1SE) em ONNX**, ensemble dos dois, crop 2,7×/4,0×, 80×80 | Apache-2.0 no código **e** nos pesos versionados no repo; ~1,7 MB por modelo; roda em CPU/WASM | `facenox/face-antispoof-onnx` (600 KB INT8) como alternativa mais leve (números auto-reportados) |
| 5 | OCR de documentos | **Backend Python: RapidOCR (PP-OCRv5 mobile, ONNX) com `onnxruntime` CPU**<br>**Navegador: `tesseract.js` apenas para documentos planos/limpos** | Licença de código **e** de modelos Apache-2.0 documentada (`MODEL_LICENSES.md`); FVR **0,870** em RG/CNH (vs 0,240 do Tesseract); sem GPU | PaddleOCR (Apache-2.0, FVR 0,779) se precisar de mais linguagem/formatação |
| 6 | Comparação facial (experimental) | **Não bloquear a POC com isso.** Se necessário: **SFace (OpenCV Zoo)** apenas em ambiente interno, **condicionado a confirmação escrita da upstream** | Licença dos pesos rotulada Apache-2.0, mas **duas issues de uso comercial sem resposta** | Alternativa segura: treinar/embedding próprio, ou comprar licença (fora do escopo "sem custo") |
| 7 | Inferência | **`onnxruntime` 1.32.x (Python, MIT)** + **`onnxruntime-web` 1.31.x (MIT, WASM)** | Ambos MIT, ativos, cobrem Python 3.12 e navegador sem WebGPU. Servir a página com **COOP/COEP** para habilitar multithread | MediaPipe Tasks (Apache-2.0) onde houver modelo `.task` |

**Arquitetura sugerida (resumo):** navegador (detecção + landmarks + liveness + sinal de idade) →
envia apenas frames/crops necessários → backend Python (RapidOCR no documento + regressão de idade
+ política de decisão com margem) → auditoria/consentimento (LGPD).

---

## 9. Riscos e limitações conhecidas

1. **Idade aparente ≠ idade cronológica.** Todos os modelos estimam *apparent age* a partir de
   aparência; erro típico de anos na região limítrofe (18/21) é intrínseco. O próprio `tinylens`
   escreve no model card: *"Do not use this model to make decisions about individuals … age
   verification for legal purposes"*. **O modelo não pode ser a única barreira jurídica.**
2. **Bins de 10 anos não servem para "18+"**: `10-19` mistura 16 e 19 anos. Qualquer decisão por
   faixa exige bins menores (treino próprio) ou regressão + margem.
3. **Viés demográfico medido**: acurácia por grupo no `tinylens` varia de **57,78% (Black) a 64,00%
   (East Asian)** no val FairFace; idade erra mais em perfis laterais, baixa luz, oclusão.
4. **Licença de dados de treino é o maior risco jurídico**: UTKFace (não-comercial), IMDB-WIKI
   (só pesquisa), FairFace (CC BY 4.0 no dataset, pesos sem LICENSE), InsightFace (não-comercial).
   **Regra da POC: só pesos com declaração explícita (Apache-2.0/MIT/CC0) — senão, bloquear.**
5. **Liveness leve não cobre todo o threat model**: MiniFASNet cobre *print* e *replay*; **não**
   cobre máscara 3D, maquiagem, deepfake em vídeo ou ataque por injeção de stream. Issue #150 do
   upstream (dado de treino/comercial) segue **sem resposta**.
6. **OCR de foto de documento é fraco**: mesmo o melhor motor do benchmark BR deixou ~1 campo em 12
   por ler; Tesseract/EasyOCR estão **praticamente inviáveis** em foto de RG/CNH. Sempre haverá
   revisão/validação adicional (ex.: CPF/DIC numérico, QR/CIN, checksum).
7. **Performance sem GPU**: latências publicadas são de máquinas de referência; em CPU de usuário
   final (WASM, 1 thread sem COOP/COEP) tudo fica mais lento. **Medir na POC** — não há benchmark
   publicado equivalente ao nosso alvo.
8. **Requisito de infraestrutura**: `onnxruntime-web` multithread exige **COOP/COEP**
   (`crossOriginIsolated`); sem isso há queda para 1 thread. WebGPU fica fora do caminho crítico.
9. **LGPD/biometria**: rosto é dado biométrico; exigem base legal, consentimento específico,
   retenção mínima, criptografia em repouso/em trânsito, DPO e política de descarte. A POC deve
   **não** persistir imagens sem necessidade.
10. **Números de benchmark citados são de terceiros** (Google, autores dos repositórios, ENIAC 2026,
    teses) e **não foram reproduzidos por nós**. Antes do SaaS, reaferir com amostra própria.
11. **Projetos sem manutenção**: Silent-Face (ago/2020), face-api.js (mar/2020), EasyOCR (set/2024).
    Isolar atrás de uma interface própria para permitir troca.

---

## 10. Pendências de verificação (antes do SaaS)

- [ ] Confirmar licença dos pesos do **SFace** com a upstream (issues #313/#318 do opencv_zoo).
- [ ] Confirmar com **minivision-ai** dado de treino/comercial do Silent-Face (issue #150).
- [ ] Confirmar licença dos pesos **FairFace** (não há LICENSE no upstream `dchen236/FairFace`).
- [x] ~~Confirmar tamanho exato da entrada do `age-v1.onnx`~~ — confirmado com `onnxruntime`
      em 22/12/2026: `[N,3,64,64]` RGB float32, saída `[N,81]` (ver §3).
- [x] ~~Baixar e auditar hashes (SHA-256) dos artefatos das Fases 2/3~~ — YuNet e MiniFASNet V2
      com hash fixado em `apps/api/scripts/download_models.py` e `models/manifest.json`;
      `age-v1.onnx` embutido no pacote `age-and-gender` (wheel do PyPI). OCR/comparação
      facial (Fase 4) seguem pendentes.
- [ ] Benchmark interno de latência em CPU (backend e navegador) com a máquina-alvo.
- [ ] Revisão jurídica de LGPD/biometria e dos termos de cada licença.
