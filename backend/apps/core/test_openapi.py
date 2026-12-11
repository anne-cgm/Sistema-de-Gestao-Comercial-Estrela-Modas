from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from django.core.management import call_command
from django.test import SimpleTestCase, override_settings
from django.views.decorators.http import require_http_methods

from .management.commands.atualizar_documentacao import _allowed_methods


@override_settings(DEBUG=True)
class OpenAPISwaggerTests(SimpleTestCase):
    def test_djo_docs_page_loads_and_references_openapi_endpoint(self):
        response = self.client.get("/docs")

        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response["Content-Type"])
        self.assertContains(response, 'url: "/openapi.json"')
        self.assertIn("csrftoken", response.cookies)

    def test_djo_serves_maintained_yaml_as_json(self):
        response = self.client.get("/openapi.json")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("application/json"))
        schema = response.json()
        self.assertEqual(schema["info"]["title"], "API Estrela Modas")
        self.assertIn("/api/clientes/", schema["paths"])
        self.assertIn("components", schema)

    def test_schema_contains_only_api_endpoints(self):
        schema = self.client.get("/openapi.json").json()

        self.assertTrue(schema["paths"])
        self.assertTrue(
            all(
                path.startswith("/api/") or path == "/trocas/consultar-qr/"
                for path in schema["paths"]
            )
        )
        self.assertFalse(any(path.startswith("/admin/") for path in schema["paths"]))


class OpenAPIRouteReconciliationTests(SimpleTestCase):
    def test_http_methods_are_read_from_django_require_decorators(self):
        @require_http_methods(["PATCH", "DELETE"])
        def update_or_delete(request):
            return None

        self.assertEqual(_allowed_methods(update_or_delete), ["PATCH", "DELETE"])

    def test_command_adds_missing_routes_without_replacing_manual_operations(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            docs = root / "docs" / "api"
            docs.mkdir(parents=True)
            spec_path = docs / "openapi.yaml"
            spec_path.write_text(
                "openapi: 3.0.3\n"
                "info:\n  title: API manual\n  version: '9.0'\n"
                "paths:\n  /clientes/:\n    get:\n      summary: Resumo manual preservado\n"
                "      responses:\n        '200':\n          description: Resposta manual\n",
                encoding="utf-8",
            )

            with override_settings(BASE_DIR=root):
                call_command("atualizar_documentacao", verbosity=0)
                first_write = spec_path.read_text(encoding="utf-8")
                call_command("atualizar_documentacao", verbosity=0)

            document = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
            self.assertEqual(document["info"]["title"], "API manual")
            self.assertEqual(document["paths"]["/api/clientes/"]["get"]["summary"], "Resumo manual preservado")
            self.assertIn("/api/usuarios/", document["paths"])
            self.assertNotIn("/admin/", document["paths"])
            self.assertIn("x-documentation-pending", document["paths"]["/api/acesso-atual/"])
            self.assertEqual(spec_path.read_text(encoding="utf-8"), first_write)
