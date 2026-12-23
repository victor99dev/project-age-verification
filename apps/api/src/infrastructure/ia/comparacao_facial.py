"""SFace local, one-to-one only. Feature vectors are scoped to each invocation."""
from pathlib import Path

import cv2
import numpy as np

from domain.laboratorio import ModeloIndisponivel
from infrastructure.config import get_settings
from infrastructure.ia.detector_facial import obter_detector

LIMIAR = 0.45


def comparar(documento: np.ndarray, selfie: np.ndarray) -> float | None:
    models = Path(get_settings().modelos_dir)
    detector = obter_detector(models / "face_detection_yunet_2023mar.onnx")
    try:
        recognizer = cv2.FaceRecognizerSF.create(
            str(models / "face_recognition_sface_2021dec.onnx"), ""
        )
        features = []
        for image in (documento, selfie):
            scale = min(1.0, 1400 / max(image.shape[:2]))
            image = cv2.resize(image, None, fx=scale, fy=scale)
            faces = detector.detectar(image)
            if len(faces) != 1 or min(faces[0].largura, faces[0].altura) < 40:
                return None
            face = faces[0]
            row = np.float32([
                face.esquerda, face.topo, face.largura, face.altura,
                *[value for pair in face.landmarks for value in pair], face.pontuacao,
            ])
            features.append(recognizer.feature(recognizer.alignCrop(image, row)))
        score = recognizer.match(*features, cv2.FaceRecognizerSF_FR_COSINE)
        return round(float(score), 4) if np.isfinite(score) else None
    except cv2.error as exc:
        raise ModeloIndisponivel("Comparação facial SFace indisponível.") from exc

