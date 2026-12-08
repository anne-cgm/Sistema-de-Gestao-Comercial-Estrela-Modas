"""Reconcile real API routes with the maintained OpenAPI file, preserving manual text."""

from __future__ import annotations

import inspect
import re
from pathlib import Path

import yaml
from djo.generator import discover_endpoints
from django.core.management.base import BaseCommand, CommandError


# This existing JSON endpoint predates the /api/ URL convention. Register any
# future non-/api route explicitly here after confirming it is an API endpoint.
LEGACY_JSON_API_NAMES = {"consultar_peca_qr"}
# These two read-only views are called with GET by the existing JavaScript but
# lack require_GET. Document the verified client method and retain a warning
# that Django itself does not reject other verbs for these functions.
UNRESTRICTED_VIEW_METHODS = {
    "api_acesso_atual": ("GET",),
    "consultar_peca_qr": ("GET",),
}
UNRESTRICTED_METHOD_NOTE = (
    "GET is used by the current frontend, but the view has no require_GET decorator; "
    "other HTTP methods are not explicitly rejected by Django."
)
METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")
QUERY_PARAMETER = re.compile(
    r"request\.GET\.get\(\s*['\"](?P<name>[\w-]+)['\"]"
    r"(?:\s*,\s*(?P<default>[^)]+))?\s*\)"
)
PATH_PARAMETER = re.compile(r"<(?:(?P<converter>\w+):)?(?P<name>\w+)>|\{(?P<braced_name>\w+)\}")


class OpenAPIDumper(yaml.SafeDumper):
    """Avoid YAML anchors in generated OpenAPI so common tooling stays simple."""

    def ignore_aliases(self, data):
        return True


def _unwrap_chain(callback):
    seen = set()
    while callback is not None and id(callback) not in seen:
        seen.add(id(callback))
        yield callback
        callback = getattr(callback, "__wrapped__", None)


def _allowed_methods(callback):
    """Read Django's require_http_methods/require_GET closure without guessing."""
    constraints = []
    for wrapped in _unwrap_chain(callback):
        try:
            methods = inspect.getclosurevars(wrapped).nonlocals.get("request_method_list")
        except (TypeError, ValueError):
            methods = None
        if methods:
            constraints.append({str(method).upper() for method in methods})
    if not constraints:
        return None
    return sorted(set.intersection(*constraints), key=METHODS.index)


def _source(callback):
    try:
        return inspect.getsource(inspect.unwrap(callback))
    except (OSError, TypeError):
        return ""


def _api_route(path, callback):
    name = getattr(callback, "__name__", "")
    return path == "/api" or path.startswith("/api/") or name in LEGACY_JSON_API_NAMES


def _tag(callback):
    module_parts = callback.__module__.split(".")
    app_name = module_parts[1] if len(module_parts) > 1 and module_parts[0] == "apps" else "API"
    labels = {
        "clientes": "Clientes",
        "usuarios": "Usuários",
        "vendas": "Vendas",
        "produtos": "Produtos",
        "estoque": "Estoque e compras",
        "trocas": "Trocas",
        "core": "Despesas e sistema",
    }
    return labels.get(app_name, app_name.replace("_", " ").title())


def _methods(callback):
    return _allowed_methods(callback) or UNRESTRICTED_VIEW_METHODS.get(callback.__name__)


def _path_parameters(path, url_pattern):
    parameters = []
    for match in PATH_PARAMETER.finditer(path):
        name = match.group("name") or match.group("braced_name")
        converter_object = getattr(url_pattern.pattern, "converters", {}).get(name)
        converter = type(converter_object).__name__ if converter_object else match.group("converter") or "str"
        schema = {"type": "integer"} if converter in {"IntConverter", "int", "intcomma"} else {"type": "string"}
        if converter in {"UUIDConverter", "uuid"}:
            schema["format"] = "uuid"
        parameters.append({
            "name": name,
            "in": "path",
            "required": True,
            "schema": schema,
        })
    return parameters


def _query_parameters(source):
    parameters = []
    for match in QUERY_PARAMETER.finditer(source):
        name, default = match.group("name"), (match.group("default") or "").strip()
        schema = {"type": "integer"} if default.lstrip("-'").isdigit() else {"type": "string"}
        if not any(item["name"] == name for item in parameters):
            parameters.append({
                "name": name,
                "in": "query",
                "required": False,
                "schema": schema,
            })
    return parameters


def _new_operation(path, callback, method, url_pattern):
    name = callback.__name__
    doc = inspect.getdoc(inspect.unwrap(callback)) or ""
    summary = doc.splitlines()[0] if doc else name.replace("api_", "").replace("_", " ").capitalize()
    pending = [
        "Descrever campos JSON e regras de validação com base no contrato da view.",
        "Confirmar autenticação, permissões e respostas de erro específicas.",
    ]
    operation = {
        "tags": [_tag(callback)],
        "summary": summary,
        "operationId": name,
        "responses": {"default": {"description": "Resposta ainda precisa de documentação manual."}},
        "x-documentation-pending": pending,
    }
    parameters = _path_parameters(path, url_pattern)
    source = _source(callback)
    parameters.extend(_query_parameters(source))
    if parameters:
        operation["parameters"] = parameters
    if method in {"POST", "PUT", "PATCH"} and ("request.body" in source or "json.loads" in source):
        operation["requestBody"] = {
            "required": True,
            "content": {"application/json": {"schema": {"type": "object"}}},
            "description": "Campos ainda precisam ser documentados manualmente.",
        }
    return operation


class Command(BaseCommand):
    help = "Atualiza rotas no OpenAPI sem substituir descrições ou operações manuais."
    spec_path = None

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Mostra alterações sem gravar o YAML.")
        parser.add_argument("--check", action="store_true", help="Valida a cobertura sem alterar o arquivo.")

    def handle(self, *args, **options):
        path = Path(self.spec_path) if self.spec_path else Path("docs/api/openapi.yaml")
        if not path.is_absolute():
            from django.conf import settings
            path = Path(settings.BASE_DIR) / path
        if not path.exists():
            raise CommandError(f"Arquivo OpenAPI não encontrado: {path}")
        try:
            document = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as error:
            raise CommandError(f"Não foi possível ler o YAML: {error}") from error
        if not isinstance(document, dict) or not isinstance(document.get("paths"), dict):
            raise CommandError("O YAML precisa conter um objeto OpenAPI com a chave paths.")

        paths = document["paths"]
        endpoints = discover_endpoints()
        api_endpoints = [(route, pattern) for route, pattern in endpoints if _api_route(route, pattern.callback)]
        api_routes = {route for route, _ in api_endpoints}
        # Older hand-written entries used a server base ending in /api. Move
        # their keys to canonical full request paths while keeping every value.
        for old_path in list(paths):
            if old_path.startswith("/api/"):
                continue
            candidate = "/api" + old_path if old_path.startswith("/") else None
            if candidate in api_routes and candidate not in paths:
                paths[candidate] = paths.pop(old_path)

        additions = 0
        warnings = []
        for route, url_pattern in api_endpoints:
            callback = url_pattern.callback
            item = paths.setdefault(route, {})
            methods = _methods(callback)
            if methods is None:
                note = f"{route} ({callback.__name__}): método HTTP sem decorator require_*; confirmar manualmente."
                warnings.append(note)
                pending = item.setdefault("x-documentation-pending", [])
                if isinstance(pending, str):
                    pending = [pending]
                    item["x-documentation-pending"] = pending
                if note not in pending:
                    pending.append(note)
                    additions += 1
                continue
            if callback.__name__ in UNRESTRICTED_VIEW_METHODS:
                note = f"{route}: {UNRESTRICTED_METHOD_NOTE}"
                warnings.append(note)
                pending = item.setdefault("x-documentation-pending", [])
                if isinstance(pending, str):
                    pending = [pending]
                    item["x-documentation-pending"] = pending
                if note not in pending:
                    pending.append(note)
                    additions += 1
            for method in methods:
                key = method.lower()
                if key not in item:
                    item[key] = _new_operation(route, callback, method, url_pattern)
                    tags = document.setdefault("tags", [])
                    tag_name = _tag(callback)
                    if tag_name not in {tag.get("name") for tag in tags if isinstance(tag, dict)}:
                        tags.append({"name": tag_name})
                    additions += 1
                    warnings.append(f"{route} {method}: operação criada como rascunho; revisar campos, respostas e permissões.")

        if options["check"]:
            missing = []
            for route, url_pattern in api_endpoints:
                callback = url_pattern.callback
                methods = _methods(callback)
                if methods is None:
                    missing.append(f"{route} (método não verificado; documentar manualmente)")
                else:
                    missing.extend(f"{route} {method}" for method in methods if method.lower() not in paths.get(route, {}))
                    unexpected = [key.upper() for key in paths.get(route, {}) if key.lower() in {m.lower() for m in METHODS} and key.lower() not in {m.lower() for m in methods}]
                    missing.extend(f"{route} {method} (método documentado sem suporte declarado)" for method in unexpected)
            stale_paths = [route for route, item in paths.items() if route not in api_routes and any(key.lower() in {m.lower() for m in METHODS} for key in item)]
            missing.extend(f"{route} (rota documentada não encontrada)" for route in stale_paths)
            if missing:
                raise CommandError("Rotas ainda não representadas: " + ", ".join(missing))

        if additions and not options["check"] and not options["dry_run"]:
            path.write_text(
                yaml.dump(document, Dumper=OpenAPIDumper, allow_unicode=True, sort_keys=False, width=100),
                encoding="utf-8",
            )
        if options["dry_run"]:
            self.stdout.write(f"Prévia: {additions} ajuste(s); nenhum arquivo foi gravado.")
        elif options["check"]:
            self.stdout.write("Rotas atuais estão representadas no OpenAPI.")
        else:
            self.stdout.write(f"OpenAPI atualizado: {additions} ajuste(s).")
        for warning in warnings:
            self.stdout.write(self.style.WARNING("Revisão manual: " + warning))
