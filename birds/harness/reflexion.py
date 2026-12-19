from __future__ import annotations

import re

EMPTY_RESULT = {
    "fr": "La génération s’est interrompue sans réponse exploitable.",
    "en": "Generation ended without a usable response.",
}


def resume_note(lang: str, *, page: bool) -> str:
    if lang == "en":
        return (
            "Write the complete page now, starting with index.html in a named code block. Include all local styles and scripts. Keep the implementation compact, without an introduction."
            if page
            else "Resume the current step using existing results. Return the next necessary tool call or a concise, complete answer. Do not repeat successful actions."
        )
    return (
        "Écris directement la page complète en commençant par index.html dans un bloc de code nommé. Inclus tous les styles et scripts locaux. Reste concis, sans introduction."
        if page
        else "Reprends l’étape en cours avec les résultats disponibles. Donne le prochain appel d’outil nécessaire ou une réponse complète et concise. Ne répète aucune action réussie."
    )


_DRAFT_START = re.compile(
    "```|<!doctype\\s+html|</?(?:html|head|body|meta|script|style|svg|polygon|path|img|section|h[1-6])\\b|(?:^|\\n)\\s*(?:from bird(?:deck|sheet|doc) import|import bird(?:deck|sheet|doc))\\b",
    re.I,
)


def trace_text(text: str) -> str:
    start = _DRAFT_START.search(text)
    return text[: start.start()] if start else text
