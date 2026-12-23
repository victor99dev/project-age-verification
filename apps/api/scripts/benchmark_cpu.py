"""Run real CPU inference against Docker Compose, using only test samples."""
import argparse
import math
import platform
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import httpx
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FACE = (ROOT / "tests/fixtures/image_T1.jpg").read_bytes()


def synthetic_document(kind: str, born="01/02/1990"):
    image = np.full((720, 1150, 3), 240, np.uint8)
    image[:45] = image[-45:] = 25
    image[:, :55] = image[:, -55:] = 25
    for text, pos, size in [
        (kind + " - AMOSTRA SINTETICA", (95, 160), 1.7),
        ("NASCIMENTO: " + born, (95, 285), 1.5),
        ("SEM VALIDADE", (95, 400), 1.4),
    ]:
        cv2.putText(image, text, pos, cv2.FONT_HERSHEY_SIMPLEX, size, (25, 25, 25), 3)
    # Portrait from the existing authorized test fixture, placed on a fictitious card.
    photo = cv2.imdecode(np.frombuffer(FACE, np.uint8), cv2.IMREAD_COLOR)
    if photo is not None:
        ratio = min(285 / photo.shape[1], 360 / photo.shape[0])
        photo = cv2.resize(photo, None, fx=ratio, fy=ratio)
        h, w = photo.shape[:2]
        image[290:290+h, 750:750+w] = photo
    return cv2.imencode(".png", image)[1].tobytes()


def run(base, n):
    with httpx.Client(base_url=base, timeout=45) as client:
        for kind in ("RG", "CIN", "CNH"):
            response = client.post("/api/v1/laboratorio/documento",
                                   files={"file": ("synthetic.png", synthetic_document(kind))})
            response.raise_for_status()
            data = response.json()
            assert data["tipo"] == kind and data["idade"] in (35, 36, 37), data
            print(f"Synthetic {kind}: OCR valid; perspective={data['perspectiva_corrigida']}")

        scenarios = {
            "Estimativa facial": ("face", lambda: {"file": ("face.jpg", FACE)}, {}, "experimental"),
            "Prova de vida (10 quadros)": ("liveness",
                lambda: [("frames", ("frame.jpg", FACE)) for _ in range(10)],
                {"desafio": "pisque", "evidencias": '{"piscadas":3}'}, "aprovado_experimental"),
            "OCR CIN": ("documento", lambda: {"file": ("doc.png", synthetic_document("CIN"))}, {}, 36),
            "OCR + SFace": ("documento", lambda: {"file": ("doc.png", synthetic_document("CIN")),
                "selfie": ("face.jpg", FACE)}, {}, 36),
        }
        print(f"Host: {platform.platform()} | amostras medidas por cenário: {n}")
        print("| Operação | Média API (ms) | p50 API (ms) | p95 API (ms) | p50 HTTP (ms) |")
        print("| --- | ---: | ---: | ---: | ---: |")
        for name, (path, files, fields, expected) in scenarios.items():
            api_times, http_times = [], []
            for i in range(n + 1):
                payload = files()
                then = time.perf_counter()
                response = client.post("/api/v1/laboratorio/" + path, files=payload, data=fields)
                elapsed = (time.perf_counter() - then) * 1000
                response.raise_for_status()
                result = response.json()
                out = result["idade"] if path == "documento" else result["resultado"]
                assert out == expected, result
                if name == "OCR + SFace":
                    assert result["similaridade"] is not None and result["similaridade"] > .45, result
                if i:
                    api_times.append(result["tempo_processamento_ms"])
                    http_times.append(elapsed)
            p95 = sorted(api_times)[math.ceil(.95 * n) - 1]
            print(f"| {name} | {statistics.mean(api_times):.2f} | {statistics.median(api_times):.2f} | {p95:.2f} | {statistics.median(http_times):.2f} |")

        health = [client.get("/api/v1/health").elapsed.total_seconds() * 1000 for _ in range(n)]
        print(f"Health p50: {statistics.median(health):.2f} ms")

        doc = synthetic_document("CIN")

        def concurrent_request(_):
            response = client.post("/api/v1/laboratorio/documento", files={"file": ("doc.png", doc)})
            response.raise_for_status()
            assert response.json()["tipo"] == "CIN"
            return response.elapsed.total_seconds() * 1000

        with ThreadPoolExecutor(max_workers=4) as executor:
            start = time.perf_counter()
            parallel = list(executor.map(concurrent_request, range(4)))
        print(f"OCR concorrente: 4/4 em {(time.perf_counter()-start)*1000:.2f} ms; "
              f"p50 HTTP {statistics.median(parallel):.2f} ms, máximo {max(parallel):.2f} ms")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--api", default="http://localhost:8000")
    args.add_argument("--samples", default=10, type=int, choices=range(1, 101), metavar="1–100")
    options = args.parse_args()
    run(options.api, options.samples)

