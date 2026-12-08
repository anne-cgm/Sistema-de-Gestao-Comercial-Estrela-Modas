"""Serve the maintained OpenAPI document through Djo's Swagger UI endpoint."""

from __future__ import annotations

import json
from pathlib import Path

import yaml
from django.conf import settings
from django.http import HttpResponse
from django.middleware.csrf import CsrfViewMiddleware, get_token


class OpenAPISpecMiddleware:
    """Replace only Djo's generated schema response with the checked-in YAML."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        original_response = response
        try:
            from djo.config import config as djo_config, is_enabled

            configured_path = djo_config().get("OPENAPI_URL", "/openapi.json")
            openapi_path = "/" + configured_path.strip("/")
            docs_configured_path = djo_config().get("DOCS_URL", "/docs")
            docs_path = "/" + docs_configured_path.strip("/")
            if (
                is_enabled()
                and request.method == "GET"
                and request.path.rstrip("/") == docs_path.rstrip("/")
                and response.status_code == 200
            ):
                # Djo handles /docs before CsrfViewMiddleware in Django's chain.
                # Set the normal CSRF cookie so Swagger's request interceptor can
                # send X-CSRFToken when Try it out invokes write endpoints.
                get_token(request)
                response = CsrfViewMiddleware(lambda _request: response).process_response(request, response)
            if (
                not is_enabled()
                or request.method != "GET"
                or request.path.rstrip("/") != openapi_path.rstrip("/")
                or response.status_code != 200
            ):
                return response

            spec_path = Path(settings.BASE_DIR) / "docs" / "api" / "openapi.yaml"
            with spec_path.open("r", encoding="utf-8") as document:
                schema = yaml.safe_load(document)
            if not isinstance(schema, dict) or not str(schema.get("openapi", "")).startswith("3."):
                raise ValueError("The OpenAPI document must be an OpenAPI 3.x mapping.")

            response.content = json.dumps(schema, ensure_ascii=False, indent=2).encode("utf-8")
            response["Content-Type"] = "application/json; charset=utf-8"
            response["Content-Length"] = str(len(response.content))
        except (OSError, yaml.YAMLError, ValueError) as error:
            # Do not silently fall back to Djo's incomplete generated schema.
            response = HttpResponse(
                "OpenAPI document is unavailable or invalid.",
                status=500,
                content_type="text/plain; charset=utf-8",
            )
            # Keep security headers already applied by inner middleware.
            for header in ("X-Content-Type-Options", "X-Frame-Options", "Strict-Transport-Security"):
                if header in original_response.headers:
                    response[header] = original_response[header]
        return response
