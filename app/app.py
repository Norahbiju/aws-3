"""A small, stateless retail storefront designed for AWS Lambda."""

from __future__ import annotations

import base64
import io
import os
from http import HTTPStatus
from typing import Callable, Iterable
from urllib.parse import urlencode

from flask import Flask, jsonify, render_template

app = Flask(__name__)

PRODUCTS = (
    {
        "id": "coffee-001",
        "name": "Monsoon Roast Coffee",
        "description": "A smooth, medium roast with cocoa and spice notes.",
        "price": 699,
        "emoji": "☕",
    },
    {
        "id": "bag-002",
        "name": "Everyday Canvas Tote",
        "description": "A sturdy reusable tote for errands and weekend markets.",
        "price": 849,
        "emoji": "👜",
    },
    {
        "id": "lamp-003",
        "name": "Warm Glow Desk Lamp",
        "description": "Compact task lighting with a calm, warm-white finish.",
        "price": 1899,
        "emoji": "💡",
    },
    {
        "id": "bottle-004",
        "name": "Steel Trail Bottle",
        "description": "A double-wall bottle that keeps drinks cold all day.",
        "price": 1099,
        "emoji": "🧴",
    },
)


@app.get("/")
def storefront():
    return render_template("index.html", products=PRODUCTS)


@app.get("/api/products")
def products():
    return jsonify({"products": PRODUCTS, "count": len(PRODUCTS)})


@app.get("/api/products/<product_id>")
def product(product_id: str):
    item = next((entry for entry in PRODUCTS if entry["id"] == product_id), None)
    if item is None:
        return jsonify({"error": "Product not found"}), HTTPStatus.NOT_FOUND
    return jsonify(item)


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "retail-storefront"})


@app.errorhandler(404)
def not_found(_error):
    return jsonify({"error": "Not found"}), HTTPStatus.NOT_FOUND


def _request_environ(event: dict) -> dict:
    """Translate API Gateway payload v2 (and v1) into a WSGI environment."""
    request_context = event.get("requestContext", {})
    http_context = request_context.get("http", {})
    headers = {key.lower(): value for key, value in (event.get("headers") or {}).items()}
    body = event.get("body") or ""
    if event.get("isBase64Encoded"):
        body_bytes = base64.b64decode(body)
    else:
        body_bytes = body.encode("utf-8")

    method = http_context.get("method") or event.get("httpMethod", "GET")
    path = event.get("rawPath") or event.get("path") or "/"
    query = event.get("rawQueryString")
    if query is None:
        query = urlencode(event.get("queryStringParameters") or {})

    host = headers.get("host", "lambda")
    server_name, _, server_port = host.partition(":")
    environ = {
        "REQUEST_METHOD": method,
        "SCRIPT_NAME": "",
        "PATH_INFO": path,
        "QUERY_STRING": query,
        "SERVER_NAME": server_name,
        "SERVER_PORT": server_port or "443",
        "SERVER_PROTOCOL": "HTTP/1.1",
        "wsgi.version": (1, 0),
        "wsgi.url_scheme": headers.get("x-forwarded-proto", "https"),
        "wsgi.input": io.BytesIO(body_bytes),
        "wsgi.errors": io.StringIO(),
        "wsgi.multithread": False,
        "wsgi.multiprocess": False,
        "wsgi.run_once": True,
        "CONTENT_LENGTH": str(len(body_bytes)),
        "REMOTE_ADDR": http_context.get("sourceIp", ""),
    }
    for name, value in headers.items():
        normalized = name.upper().replace("-", "_")
        if normalized == "CONTENT_TYPE":
            environ["CONTENT_TYPE"] = value
        elif normalized != "CONTENT_LENGTH":
            environ[f"HTTP_{normalized}"] = value
    return environ


def lambda_handler(event: dict, _context) -> dict:
    """AWS Lambda handler for API Gateway HTTP API proxy events."""
    response: dict = {}

    def start_response(
        status: str,
        headers: list[tuple[str, str]],
        _exc_info=None,
    ) -> Callable[[bytes], None]:
        response["statusCode"] = int(status.split(" ", 1)[0])
        response_headers: dict[str, str] = {}
        cookies: list[str] = []
        for name, value in headers:
            if name.lower() == "set-cookie":
                cookies.append(value)
            else:
                response_headers[name] = value
        response["headers"] = response_headers
        if cookies:
            response["cookies"] = cookies
        return lambda _data: None

    result: Iterable[bytes] = app(_request_environ(event), start_response)
    try:
        payload = b"".join(result)
    finally:
        close = getattr(result, "close", None)
        if close:
            close()

    content_type = response.get("headers", {}).get("Content-Type", "")
    is_text = (
        content_type.startswith("text/")
        or "json" in content_type
        or "javascript" in content_type
        or "xml" in content_type
    )
    response["isBase64Encoded"] = not is_text
    response["body"] = (
        payload.decode("utf-8") if is_text else base64.b64encode(payload).decode("ascii")
    )
    return response


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=True)
