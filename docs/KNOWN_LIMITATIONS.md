# Limitações da POC

- Estimativa facial mede idade aparente. O OCR lê campos em documentos de teste e não atesta autenticidade. A comparação SFace é experimental, individual e opcional.
- Prova de vida usa sequência curta, análise temporal e anti-spoofing em CPU. Máscaras tridimensionais, deepfakes e injeção de vídeo estão fora da cobertura validada.
- O limiar facial, a margem etária e o limiar de comparação ainda precisam de calibração com uma amostra representativa. O benchmark mede desempenho, sem validar acurácia por grupo ou perto do limiar.
- Não há consulta a bases governamentais, certificação, homologação ou validação da conformidade regulatória nesta POC. As amostras de documento são sintéticas.
- A demonstração de cenários é limitada ao servidor local em desenvolvimento. Fora do sandbox, o emprego dos modelos e respectivas condições de uso exige revisão.
- Com a chave de assinatura efêmera de desenvolvimento, reiniciar a API invalida os comprovantes anteriores. Use uma chave estável montada como segredo para cenários com reinício.
- O leitor de documento e a reprodução automática no navegador não substituem validação manual de câmera física, acessibilidade ampliada e cobertura de dispositivos.

