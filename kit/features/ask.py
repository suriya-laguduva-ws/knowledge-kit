"""Ask a question and get an answer that cites passages from the library."""

from kit import html
from kit.core.agent import AgentError
from kit.core.ask import ask

TITLE = "Ask"
ORDER = 25


def _form(question=""):
    return (
        '<form method="get" action="/ask">'
        f'<label for="q">Question</label><input id="q" name="q" type="text" value="{html.escape(question)}">'
        '<button type="submit">Ask</button></form>'
    )


def handle(request):
    question = request.query.get("q", "").strip()
    body = _form(question)
    if not question:
        return html.page(request, TITLE, body + "<p>Type a question</p>")

    try:
        result = ask(request.config, question)
    except AgentError as error:
        return html.page(request, TITLE, body + f'<p class="error">{html.escape(str(error))}</p>')

    if result["answer"] is None:
        return html.page(request, TITLE, body + "<p>Nothing in your library matches this question</p>")

    body += f'<div class="card"><p>{html.escape(result["answer"])}</p></div><h2>Passages</h2>'
    for number, passage in enumerate(result["passages"], 1):
        citation = passage["title"]
        if passage["section"]:
            citation += f' > {passage["section"]}'
        citation += f', line {passage["line"]}'
        body += (
            '<article class="card">'
            f'<p class="cite">[{number}] {html.escape(citation)}</p>'
            f'<p>{html.escape(passage["passage"])}</p>'
            "</article>"
        )
    return html.page(request, TITLE, body)
