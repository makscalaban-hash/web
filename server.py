"""Простое веб-приложение на стандартной библиотеке Python (без фреймворков).

Запуск: python server.py, затем открыть http://localhost:8000/
"""

import html
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

HOST = "localhost"
PORT = 8000
TEMPLATES_DIR = Path(__file__).parent / "templates"

# Маршрут -> (файл шаблона, заголовок страницы, пункт меню, который подсвечивается)
PAGES = {
    "/": ("contacts", "Контакты", "contacts"),
    "/contacts": ("contacts", "Контакты", "contacts"),
    "/home": ("home", "Главная", "home"),
    "/category": ("category", "Категория 1", "categories"),
    "/catalog": ("catalog", "Каталог", "home"),
}
NAV_ITEMS = ("home", "categories", "orders", "contacts")

FALLBACK_500_HTML = (
    "<!doctype html><html lang='ru'><head><meta charset='utf-8'><title>500</title></head>"
    "<body><h1>500</h1><p>Ошибка сервера</p></body></html>"
)


def read_template(name: str) -> str:
    """Читает HTML-шаблон из папки templates с помощью контекстного менеджера."""
    with open(TEMPLATES_DIR / f"{name}.html", encoding="utf-8") as file:
        return file.read()


def render(template: str, title: str, active: str, alert: str = "") -> str:
    """Вставляет страницу в общий каркас (хедер, футер, Bootstrap)."""
    content = read_template(template).replace("{{ alert }}", alert)
    page = (
        read_template("base")
        .replace("{{ title }}", title)
        .replace("{{ content }}", content)
    )
    for item in NAV_ITEMS:
        page = page.replace(
            f"{{{{ active_{item} }}}}", " active" if item == active else ""
        )
    return page


class SiteHandler(BaseHTTPRequestHandler):
    """Обработчик GET- и POST-запросов."""

    def do_GET(self) -> None:
        path = urlsplit(self.path).path.rstrip("/") or "/"

        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return

        page = PAGES.get(path)
        if page is None:
            self._send_page(404, "404", "Страница не найдена", "")
        else:
            template, title, active = page
            self._send_page(200, template, title, active)

    def do_POST(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = 0
        body = self.rfile.read(length).decode("utf-8", errors="replace")
        content_type = self.headers.get("Content-Type", "")

        print("=" * 50)
        print(f"POST {self.path} от {self.client_address[0]}")
        print(f"Content-Type: {content_type}")
        print(f"Тело запроса: {body}")

        fields = {}
        if "application/x-www-form-urlencoded" in content_type:
            fields = {key: values[0] for key, values in parse_qs(body).items()}
            for key, value in fields.items():
                print(f"  {key}: {value}")
        elif "application/json" in content_type:
            try:
                print(f"  JSON: {json.loads(body)}")
            except json.JSONDecodeError:
                print("  Некорректный JSON")
        print("=" * 50)

        name = html.escape(fields.get("name", ""))
        alert = (
            '        <div class="alert alert-success text-center" role="alert">'
            f"Спасибо{', ' + name if name else ''}! Сообщение получено.</div>"
        )
        self._send_page(200, "contacts", "Контакты", "contacts", alert)

    def _send_page(
        self, status: int, template: str, title: str, active: str, alert: str = ""
    ) -> None:
        try:
            body = render(template, title, active, alert)
        except Exception as error:
            print(f"Ошибка при отображении страницы {template!r}: {error!r}")
            self._send_server_error()
            return
        self._send_html(status, body)

    def _send_server_error(self) -> None:
        try:
            body = render("500", "Ошибка сервера", "")
        except Exception:
            body = FALLBACK_500_HTML
        self._send_html(500, body)

    def _send_html(self, status: int, body: str) -> None:
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    server = HTTPServer((HOST, PORT), SiteHandler)
    print(f"Сервер запущен: http://{HOST}:{PORT}/ (остановка — Ctrl+C)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nСервер остановлен")
    finally:
        server.server_close()
