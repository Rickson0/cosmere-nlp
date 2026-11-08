import html as html_lib
from bs4 import BeautifulSoup


def limpar_html(html: str) -> str:
    if not isinstance(html, str) or not html.strip():
        return ""

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "iframe", "meta", "link"]):
        tag.decompose()

    texto = soup.get_text(separator=" ", strip=True)

    for _ in range(5):
        novo = html_lib.unescape(texto)
        if novo == texto:
            break
        texto = novo

    return " ".join(texto.split())
