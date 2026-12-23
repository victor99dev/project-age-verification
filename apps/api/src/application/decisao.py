"""Policy over minimized evidence. Only coherent, sufficient evidence can pass."""

from domain.verificacao import StatusVerificacao as Status


def decidir(evidencias: dict) -> Status:
    if "error" in evidencias.values():
        return Status.ERRO
    face = evidencias.get("facial")
    document = evidencias.get("documento")
    live = evidencias.get("liveness")
    if live == "below" or document == "mismatch":
        return Status.REPROVADO
    values = [value for value in (face, document) if value is not None]
    if "above" in values and "below" in values:
        return Status.INCONCLUSIVO
    if "below" in values:
        return Status.REPROVADO
    if "unknown" in values or (live is not None and live != "above"):
        return Status.INCONCLUSIVO
    live_age = evidencias.get("idade_prova_de_vida")
    if live_age is not None and face is not None and live_age != face:
        return Status.INCONCLUSIVO
    if document == "above" or (face == live_age == "above" and live == "above"):
        return Status.APROVADO_EXPERIMENTAL
    return Status.INCONCLUSIVO

