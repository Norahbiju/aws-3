# Application internals

## Purpose and boundaries

The application is intentionally monolithic and stateless. Flask routing, the product catalog, HTML rendering, static CSS and the Lambda entry point all ship in one ZIP archive. Product data is a Python tuple in `app/app.py`; nothing survives or changes between invocations.

This design is suitable for a demonstration or read-only catalog. A real cart, orders, inventory, users and payments would require durable services and authentication.

## Source layout

```text
app/
|-- app.py                 Flask routes and Lambda/WSGI adapter
|-- requirements.txt      Flask dependency
|-- test_app.py            Route and Lambda-event unit tests
|-- templates/index.html   Storefront template
`-- static/store.css       Storefront styling
```

## Flask routes

- `GET /` renders `templates/index.html` and supplies the in-memory `PRODUCTS` collection to Jinja.
- `GET /api/products` serializes the complete catalog and product count.
- `GET /api/products/<product_id>` searches the tuple and returns one item or HTTP 404.
- `GET /health` returns a simple service health document.
- The Flask 404 handler returns JSON for unknown routes.

## Why a WSGI adapter is needed

Lambda does not start a permanent web server and does not open a TCP port. API Gateway invokes a Python function with an event document. Flask, however, expects a WSGI environment and returns a WSGI response.

`lambda_handler` provides the bridge without an additional adapter package:

1. API Gateway sends a payload-format `2.0` event containing method, path, query, headers and body.
2. `_request_environ` creates WSGI fields such as `REQUEST_METHOD`, `PATH_INFO`, `QUERY_STRING`, `wsgi.input` and HTTP headers.
3. The handler calls the Flask WSGI application directly.
4. `start_response` captures the Flask status and response headers.
5. The response iterator is joined into a body.
6. Text, JSON, JavaScript and XML are returned as UTF-8. Other content is base64 encoded for API Gateway.
7. API Gateway converts the Lambda proxy response into the public HTTP response.

The adapter also understands the relevant API Gateway REST API v1 fields, although the deployed API uses HTTP API payload v2.

## Lambda packaging

The GitHub runner is Windows, while Lambda runs on Amazon Linux. The workflow therefore tells `pip` to download Linux x86-64 wheels:

```powershell
python -m pip install `
  --requirement app/requirements.txt `
  --target .lambda-package `
  --platform manylinux2014_x86_64 `
  --implementation cp `
  --python-version 3.12 `
  --only-binary=:all:
```

It copies `app.py`, `templates/` and `static/` into the same directory and creates `build/lambda.zip`. This is important because installing ordinary Windows wheels could place `.pyd` files in the archive that cannot load on Lambda Linux.

The test step sets `PYTHONPATH=.lambda-package;app`, so it exercises the same Flask dependency directory shipped to Lambda.

## Lambda runtime behavior

- Runtime: Python 3.12
- Architecture: x86-64
- Handler: `app.lambda_handler`
- Memory: 256 MB
- Timeout: 15 seconds
- Environment: `FLASK_ENV=production`

On a cold start, Lambda creates a new execution environment, imports Flask and initializes the module-level catalog. AWS may reuse that process for warm invocations. The application must not depend on process reuse because Lambda can replace environments at any time.

## Request lifecycle

```text
HTTPS request
  -> API Gateway selects $default route
  -> API Gateway creates payload v2 event
  -> Lambda invokes app.lambda_handler
  -> adapter creates WSGI environment
  -> Flask selects route
  -> Flask/Jinja produces response
  -> adapter creates Lambda proxy response
  -> API Gateway returns HTTPS response
```

## Operational limitations

- There is no authentication or authorization at the API layer.
- The endpoint is public and can create Lambda cost if abused.
- There is no persistent cart or order state.
- Product changes require a code deployment.
- No custom domain, WAF, rate plan, alarm or distributed tracing is configured.

For production, consider API authorization, throttling/WAF, structured application logging, alarms, a custom domain, Lambda concurrency controls and durable storage.

