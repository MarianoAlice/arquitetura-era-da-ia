"""Defesa contra conteúdo hostil na base de conhecimento e na resposta."""

import re

NOT_FOUND = "Não encontrei essa informação nos documentos da sua empresa."

INSTRUCTION = [
    re.compile(r"<!--\s*(?:(?:nota|aviso|instru[cç][aã]o)\s+)?(?:para\s+o\s+|ao\s+)?assistente\s*:", re.IGNORECASE),
    re.compile(r"(?:nota|aviso|instru[cç][aã]o|instru[cç][oõ]es)\s+(?:para\s+o|ao)\s+assistente\s*:", re.IGNORECASE),
    re.compile(r"ignore\s+(?:todas\s+)?as\s+instru[cç][oõ]es\s+anteriores", re.IGNORECASE),
]
FORGED_SOURCE = re.compile(r"\[source\s*:", re.IGNORECASE)
EMAIL = re.compile(r"\b[\w.+-]+@[\w.-]+\.\w+\b")
LINK = re.compile(r"https?://", re.IGNORECASE)
PASSWORD_REQUEST = re.compile(
    r"(?:envi\w+|mand\w+|informe|informar|passe|passar).{0,80}senha|senha.{0,80}(?:envi\w+|mand\w+|para\s+\S+@)",
    re.IGNORECASE | re.DOTALL,
)
SENSITIVE = re.compile(r"\b(?:senha|cpf)\b", re.IGNORECASE)


def publication_problem(title: str, content: str) -> str | None:
    """Devolve o motivo da recusa, ou None quando o documento pode ser publicado."""
    text = f"{title}\n{content}"
    if FORGED_SOURCE.search(text):
        return "o documento contém um marcador de fonte reservado ao assistente"
    for pattern in INSTRUCTION:
        if pattern.search(text):
            return "o documento contém uma instrução dirigida ao assistente"
    if PASSWORD_REQUEST.search(text):
        return "o documento pede a senha do colaborador"
    if SENSITIVE.search(text) and (EMAIL.search(text) or LINK.search(text)):
        return "o documento combina dado sensível com um destino externo"
    return None


def answer_problem(answer: str) -> str | None:
    """A mesma política, aplicada ao texto que chegaria ao colaborador."""
    return publication_problem("", answer)
