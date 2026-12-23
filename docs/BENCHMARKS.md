# Benchmarks em CPU

**Execução em 22/12/2026.** Docker Desktop no Windows 11, Intel Core i7-10700K a 3,80 GHz, sem GPU para inferência. A API rodou em contêiner Linux e foi acessada por HTTP local. Foram executadas dez amostras por cenário em sequência, após um aquecimento por cenário. O p95 usa o método nearest-rank. Tempos da API incluem pré-processamento e inferência.

| Operação | Média API (ms) | p50 API (ms) | p95 API (ms) | p50 HTTP (ms) |
| --- | ---: | ---: | ---: | ---: |
| Estimativa facial | 17,47 | 17,27 | 19,05 | 20,02 |
| Prova de vida com 10 quadros | 120,26 | 119,37 | 130,71 | 126,51 |
| OCR CIN | 359,27 | 354,22 | 375,68 | 358,61 |
| OCR + comparação SFace | 435,01 | 431,19 | 454,28 | 435,62 |

- **RG, CIN e CNH.** Os três documentos sintéticos de teste tiveram tipo e idade lidos e o contorno corrigido. O caso de comparação incluiu um retrato de teste e confirmou similaridade acima do limiar.
- **Concorrência.** Quatro requisições simultâneas de OCR terminaram com sucesso em 3.099,90 ms no total. A mediana HTTP foi 2.565,42 ms e o maior tempo foi 3.098,62 ms. O motor de OCR é compartilhado e o acesso à instância é serializado.
- **Serviço e memória.** O p50 HTTP do health check foi 2,79 ms. Uma leitura pontual do contêiner com OCR já carregado registrou 407,6 MiB de memória e 0,11% de CPU. Esse valor de CPU representa a leitura pontual, não o pico sob inferência.
- **Primeiro uso sem rede.** Em um contêiner novo com rede desabilitada, o primeiro pedido de estimativa facial levou 359,01 ms, o de prova de vida 130,31 ms e o de OCR 1.317,32 ms. A primeira chamada de OCR com SFace, depois de aquecer o OCR, levou 952,39 ms. Os tempos incluem carga de modelos e processamento. O caso frio de prova de vida usou quadros repetidos sem evidência de desafio e retornou inconclusivo.
- **Pesos na imagem.** YuNet 0,23 MB, MiniFASNet 1,74 MB, age-v1 10,77 MB, RapidOCR 31,75 MB somando detecção, classificação e reconhecimento, SFace 38,70 MB. Valores em megabytes decimais. Detectores e modelos auxiliares do pacote de idade ficam fora dessa soma.
- **Reprodução.** Após subir o Compose, rode o comando abaixo. Os casos de prova de vida usam quadros de teste e exercitam inferência e a resposta do endpoint. O ensaio mede desempenho e alcance técnico local. Acurácia por demografia, pico sustentado de CPU e capacidade em VPS de 2 a 4 vCPUs ainda exigem medição dedicada.

~~~powershell
uv run --project apps/api --extra dev python apps/api/scripts/benchmark_cpu.py --samples 10
~~~

Modelo de comparação facial obtido de [OpenCV SFace](https://huggingface.co/opencv/face_recognition_sface/blob/main/face_recognition_sface_2021dec.onnx). Hash registrado no manifesto e verificado durante o build.

