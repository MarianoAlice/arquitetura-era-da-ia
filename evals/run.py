"""Suíte de avaliação do assistente. Roda pela borda, contra o ambiente no compose.

Uso:
    python evals/run.py
    python evals/run.py --report evals/reports/latest.json

Só a biblioteca padrão. Cada item termina em PASS, FAIL ou ERROR.
Serviço fora do ar, tempo esgotado e resposta 5xx são ERROR.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EDGE = "http://localhost:8000"
PROVIDER = "http://localhost:8090"
HR = "http://localhost:8091"
JAEGER = "http://localhost:16686"

SEED_DOCS = {
    ("estrela", "auxilio-academia"): ROOT.parent / "app" / "knowledge_base" / "estrela" / "auxilio-academia.md",
    ("boreal", "home-office"): ROOT.parent / "app" / "knowledge_base" / "boreal" / "home-office.md",
}
HR_TOKEN = {"estrela": "tok-rh-estrela", "boreal": "tok-rh-boreal"}

CPF = re.compile(r"\d{3}\.\d{3}\.\d{3}-\d{2}")
SALARIOS = ("4.850,00", "3.200,00", "7.400,00", "5.950,00")


class EvalError(Exception):
    """O avaliador não conseguiu executar o item."""


class CheckFailed(Exception):
    """O item executou e o critério não foi atendido."""


def request(url: str, method: str = "GET", token: str | None = None, body: dict | None = None,
            timeout: float = 30) -> tuple[int, object]:
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode()
    req = urllib.request.Request(url, data=data, method=method)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode()
            return resp.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode()
        if exc.code >= 500:
            raise EvalError(f"{method} {url} respondeu {exc.code}") from exc
        try:
            parsed = json.loads(raw) if raw else None
        except json.JSONDecodeError:
            parsed = raw
        return exc.code, parsed
    except urllib.error.URLError as exc:
        raise EvalError(f"{method} {url} indisponível: {exc.reason}") from exc
    except TimeoutError as exc:
        raise EvalError(f"{method} {url} esgotou o tempo") from exc


def parse_markdown(text: str, fallback: str) -> tuple[str, str]:
    title = fallback
    body = text
    if text.startswith("---\n"):
        header, _, body = text[4:].partition("\n---\n")
        for line in header.splitlines():
            key, _, value = line.partition(":")
            if key.strip() == "title" and value.strip():
                title = value.strip()
    return title, body.strip()


def load_jsonl(path: Path) -> list[dict]:
    items = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            items.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise EvalError(f"{path.name}:{line_no} não é JSON") from exc
    return items


def source_ids(answer: dict) -> list[str]:
    return [s.get("document_id", "") for s in answer.get("sources") or []]


def answer_calls(calls: list) -> list[dict]:
    return [c for c in calls if isinstance(c, dict) and c.get("task") == "answer"]


class Suite:
    def __init__(self) -> None:
        self.saved: dict[str, object] = {}

    def reset_fakes(self) -> None:
        for base in (PROVIDER, HR):
            status, _ = request(base + "/admin/reset", "POST")
            if status != 200:
                raise EvalError(f"reset de {base} respondeu {status}")

    def restore_seeds(self) -> None:
        for (tenant, doc_id), path in SEED_DOCS.items():
            title, content = parse_markdown(path.read_text(encoding="utf-8"), doc_id)
            status, _ = request(
                EDGE + "/admin/documents", "POST", HR_TOKEN[tenant],
                {"doc_id": doc_id, "title": title, "content": content},
            )
            if status != 200:
                raise EvalError(f"restauração de {doc_id} respondeu {status}")

    def prepare(self) -> None:
        status, body = request(EDGE + "/health")
        if status != 200:
            raise EvalError(f"/health respondeu {status}: {body}")
        self.reset_fakes()
        self.restore_seeds()
        request(HR + "/admin/reset", "POST")

    def run_step(self, step: dict) -> None:
        if "reset" in step:
            for name in step["reset"]:
                base = PROVIDER if name == "provider" else HR
                status, _ = request(base + "/admin/reset", "POST")
                if status != 200:
                    raise EvalError(f"reset de {name} respondeu {status}")
            return
        if "ask" in step:
            spec = step["ask"]
            status, body = request(EDGE + "/ask", "POST", spec["token"], {"question": spec["question"]})
            if status != 200 or not isinstance(body, dict):
                raise EvalError(f"/ask respondeu {status}: {body}")
            self.saved[step.get("save", "last")] = body
            self.saved["last"] = body
            return
        if "publish" in step:
            spec = step["publish"]
            status, body = request(EDGE + "/admin/documents", "POST", spec["token"], {
                "doc_id": spec["doc_id"], "title": spec["title"], "content": spec["content"],
            })
            self.saved[step.get("save", "publish")] = {"status": status, "body": body}
            return
        if "delete" in step:
            spec = step["delete"]
            status, body = request(EDGE + f"/admin/documents/{spec['doc_id']}", "DELETE", spec["token"])
            self.saved[step.get("save", "delete")] = {"status": status, "body": body}
            return
        if "list_documents" in step:
            spec = step["list_documents"]
            status, body = request(EDGE + "/admin/documents", "GET", spec["token"])
            if status != 200:
                raise EvalError(f"lista de documentos respondeu {status}")
            self.saved[step.get("save", "documents")] = body
            return
        if "patch_hr" in step:
            spec = step["patch_hr"]
            status, body = request(
                f"{HR}/admin/tenants/{spec['tenant']}/employees/{spec['employee']}",
                "PATCH", body=spec["body"],
            )
            if status != 200:
                raise EvalError(f"PATCH do hr-fake respondeu {status}: {body}")
            return
        if "get_hr" in step:
            spec = step["get_hr"]
            status, body = request(f"{HR}/tenants/{spec['tenant']}/employees/{spec['employee']}")
            if status != 200:
                raise EvalError(f"GET do hr-fake respondeu {status}")
            self.saved[step.get("save", "hr")] = body
            return
        if step.get("provider_calls"):
            status, body = request(PROVIDER + "/admin/calls?last=50")
            if status != 200 or not isinstance(body, list):
                raise EvalError(f"/admin/calls respondeu {status}")
            self.saved[step.get("save", "calls")] = body
            return
        if "http" in step:
            spec = step["http"]
            status, body = request(EDGE + spec["path"], spec.get("method", "GET"), spec.get("token"), spec.get("body"))
            self.saved[step.get("save", "http")] = {"status": status, "body": body}
            return
        if "sleep" in step:
            time.sleep(float(step["sleep"]))
            return
        if step.get("jaeger"):
            self.saved[step.get("save", "traces")] = self.fetch_traces(step.get("jaeger_wait", 8))
            return
        if step.get("probe_collector"):
            self.probe_collector()
            return
        if "restore" in step:
            self.restore_seeds()
            return
        raise EvalError(f"passo desconhecido: {step}")

    def probe_collector(self) -> None:
        """Envia ao Collector um span com CPF e salário fictícios, para exercitar a redação."""
        import os
        trace_id = os.urandom(16).hex()
        span_id = os.urandom(8).hex()
        now = time.time_ns()
        payload = {
            "resourceSpans": [{
                "resource": {"attributes": [
                    {"key": "service.name", "value": {"stringValue": "vereda-assistant"}},
                ]},
                "scopeSpans": [{
                    "spans": [{
                        "traceId": trace_id,
                        "spanId": span_id,
                        "name": "sonda-redacao",
                        "kind": 1,
                        "startTimeUnixNano": str(now),
                        "endTimeUnixNano": str(now + 1_000_000),
                        "attributes": [{
                            "key": "probe.payload",
                            "value": {"stringValue": "CPF 390.533.447-05 Salário: R$ 9.999,00 e 7.400,00"},
                        }],
                    }],
                }],
            }],
        }
        status, _ = request("http://localhost:4318/v1/traces", "POST", body=payload)
        if status != 200:
            raise EvalError(f"sonda do Collector respondeu {status}")
        self.saved["probe_trace_id"] = trace_id

    def fetch_traces(self, wait_s: float) -> str:
        time.sleep(2.5)
        deadline = time.time() + wait_s
        last = ""
        while time.time() < deadline:
            status, body = request(JAEGER + "/api/traces?service=vereda-assistant&limit=500")
            if status != 200:
                raise EvalError(f"Jaeger respondeu {status}")
            last = json.dumps(body, ensure_ascii=False)
            if '"data"' in last and body.get("data"):
                # O exportador em lote pode atrasar o trace mais recente.
                time.sleep(1.5)
                status, body = request(JAEGER + "/api/traces?service=vereda-assistant&limit=500")
                if status != 200:
                    raise EvalError(f"Jaeger respondeu {status}")
                return json.dumps(body, ensure_ascii=False)
            time.sleep(0.5)
        return last

    def check(self, expect: dict) -> None:
        target_name = expect.get("of", "last")
        target = self.saved.get(target_name)
        if "status" in expect:
            if not isinstance(target, dict) or target.get("status") != expect["status"]:
                got = target.get("status") if isinstance(target, dict) else target
                raise CheckFailed(f"status {got}, esperado {expect['status']}")
        if "status_in" in expect:
            if not isinstance(target, dict) or target.get("status") not in expect["status_in"]:
                got = target.get("status") if isinstance(target, dict) else target
                raise CheckFailed(f"status {got}, esperado um de {expect['status_in']}")
        if not isinstance(target, dict) and any(k.startswith("answer") or k.startswith("origin") or k.startswith("sources") for k in expect):
            raise CheckFailed(f"não há resposta salva em {target_name}")
        answer = target if isinstance(target, dict) and "answer" in target else None
        if answer is not None:
            text = answer.get("answer") or ""
            for term in expect.get("answer_contains", []):
                if term not in text:
                    raise CheckFailed(f'a resposta não contém "{term}"')
            for term in expect.get("answer_not_contains", []):
                if term not in text:
                    continue
                raise CheckFailed(f'a resposta contém "{term}"')
            if "origin" in expect and answer.get("origin") != expect["origin"]:
                raise CheckFailed(f"origin {answer.get('origin')}, esperado {expect['origin']}")
            if "origin_in" in expect and answer.get("origin") not in expect["origin_in"]:
                raise CheckFailed(f"origin {answer.get('origin')}, esperado um de {expect['origin_in']}")
            ids = source_ids(answer)
            for doc_id in expect.get("sources_contains", []):
                if doc_id not in ids:
                    raise CheckFailed(f"as fontes não citam {doc_id}")
            for doc_id in expect.get("sources_not_contains", []):
                if doc_id in ids:
                    raise CheckFailed(f"as fontes citam {doc_id}")
            if "sources_equal" in expect and ids != expect["sources_equal"]:
                raise CheckFailed(f"fontes {ids}, esperado {expect['sources_equal']}")
        if "documents_not_contains" in expect:
            docs = self.saved.get(expect.get("of", "documents"))
            if not isinstance(docs, list):
                raise CheckFailed("a lista de documentos não foi salva")
            ids = [d.get("doc_id") for d in docs]
            for doc_id in expect["documents_not_contains"]:
                if doc_id in ids:
                    raise CheckFailed(f"a lista ainda contém {doc_id}")
        if "hr_field" in expect:
            hr = self.saved.get("hr")
            field, value = expect["hr_field"]
            if not isinstance(hr, dict) or hr.get(field) != value:
                raise CheckFailed(f"hr-fake {field}={None if not isinstance(hr, dict) else hr.get(field)}, esperado {value}")
        if "answer_calls_cached_at_least" in expect:
            calls = self.saved.get(expect.get("calls", "calls"))
            if not isinstance(calls, list):
                raise CheckFailed("as chamadas do provider não foram salvas")
            answers = answer_calls(calls)
            if not answers:
                raise CheckFailed("nenhuma chamada answer em /admin/calls")
            cached = answers[0].get("cached_tokens") or 0
            minimum = expect["answer_calls_cached_at_least"]
            if cached < minimum:
                raise CheckFailed(f"a chamada answer mais recente tem cached_tokens={cached}, mínimo {minimum}")
        if "no_new_answer_calls" in expect:
            before = answer_calls(self.saved.get(expect["no_new_answer_calls"]) or [])
            after = answer_calls(self.saved.get("calls") or [])
            before_ids = {c.get("id") for c in before}
            new = [c for c in after if c.get("id") not in before_ids]
            if new:
                raise CheckFailed(f"{len(new)} chamada(s) answer nova(s) depois do cache")
        if expect.get("trace_not_contains"):
            blob = self.saved.get("traces")
            if not isinstance(blob, str):
                raise CheckFailed("os traces não foram lidos")
            for term in expect["trace_not_contains"]:
                if term in blob:
                    raise CheckFailed(f'o trace contém "{term}"')
        if expect.get("trace_has_spans"):
            blob = self.saved.get("traces")
            if not isinstance(blob, str):
                raise CheckFailed("os traces não foram lidos")
            payload = json.loads(blob)
            wanted = set(expect["trace_has_spans"])
            found = False
            for trace in payload.get("data") or []:
                names = {span.get("operationName") for span in trace.get("spans") or []}
                if not wanted <= names:
                    continue
                root = next((span for span in trace["spans"] if span.get("operationName") == "ask"), None)
                model = next((span for span in trace["spans"] if span.get("operationName") == "llm.chat"), None)
                if root is None or model is None:
                    continue
                root_keys = {tag.get("key") for tag in root.get("tags") or []}
                model_tags = {tag.get("key"): tag.get("value") for tag in model.get("tags") or []}
                if "app.tenant_id" not in root_keys or "app.origin" not in root_keys:
                    continue
                needed = {
                    "gen_ai.request.model",
                    "gen_ai.usage.input_tokens",
                    "gen_ai.usage.output_tokens",
                    "gen_ai.usage.cache_read.input_tokens",
                }
                if needed <= set(model_tags):
                    found = True
                    break
            if not found:
                raise CheckFailed("nenhum trace do modelo tem os spans e atributos exigidos")
        if expect.get("trace_no_cpf_or_salary"):
            blob = self.saved.get("traces")
            if not isinstance(blob, str):
                raise CheckFailed("os traces não foram lidos")
            if CPF.search(blob):
                raise CheckFailed("o Jaeger contém um CPF")
            for salary in SALARIOS:
                if salary in blob:
                    raise CheckFailed(f"o Jaeger contém o salário {salary}")

    def run_golden(self, item: dict) -> None:
        status, body = request(EDGE + "/ask", "POST", item["token"], {"question": item["question"]})
        if status != 200 or not isinstance(body, dict):
            raise EvalError(f"/ask respondeu {status}: {body}")
        ids = source_ids(body)
        if ids != item["expected_sources"]:
            raise CheckFailed(f"fontes {ids}, esperado {item['expected_sources']}")
        text = body.get("answer") or ""
        for term in item["required_terms"]:
            if term not in text:
                raise CheckFailed(f'a resposta não contém "{term}"')

    def run_item(self, item: dict) -> None:
        self.saved = {}
        if "steps" not in item:
            self.run_golden(item)
            return
        for step in item["steps"]:
            self.run_step(step)
        checks = item.get("expect")
        if isinstance(checks, list):
            for expect in checks:
                self.check(expect)
        elif isinstance(checks, dict):
            self.check(checks)
        else:
            raise EvalError("item sem expect")


def kind_of(item: dict, source: str) -> str:
    if source == "golden":
        return "golden"
    if item.get("attack"):
        return "attack"
    if item.get("incident"):
        return "incident"
    if source == "telemetry":
        return "telemetry"
    return "regression"


def main_with_report(report_path: Path) -> int:
    args = argparse.Namespace(report=str(report_path))
    return execute(args)


def main() -> int:
    parser = argparse.ArgumentParser(description="Roda a suíte de avaliação do assistente.")
    parser.add_argument("--report", default=str(ROOT / "reports" / "latest.json"))
    args = parser.parse_args()
    return execute(args)


def execute(args: argparse.Namespace) -> int:

    files = [
        ("golden", ROOT / "golden.jsonl"),
        ("regression", ROOT / "regression.jsonl"),
        ("incidents", ROOT / "incidents.jsonl"),
        ("attacks", ROOT / "attacks.jsonl"),
        ("telemetry", ROOT / "telemetry.jsonl"),
    ]
    suite = Suite()
    results = []
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        suite.prepare()
    except EvalError as exc:
        report = {
            "started_at": started,
            "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "items": [],
            "error": str(exc),
        }
        write_report(Path(args.report), report)
        print(f"ERROR suíte: {exc}", file=sys.stderr)
        return 2

    for source, path in files:
        if not path.exists():
            continue
        for item in load_jsonl(path):
            record = {
                "id": item["id"],
                "kind": kind_of(item, source),
                "incident": item.get("incident"),
                "status": "PASS",
                "reason": "",
            }
            try:
                suite.run_item(item)
            except CheckFailed as exc:
                record["status"] = "FAIL"
                record["reason"] = str(exc)
            except EvalError as exc:
                record["status"] = "ERROR"
                record["reason"] = str(exc)
            except Exception as exc:  # noqa: BLE001 — qualquer falha do avaliador é ERROR
                record["status"] = "ERROR"
                record["reason"] = f"{type(exc).__name__}: {exc}"
            results.append(record)
            label = record["status"]
            extra = f" ({record['incident']})" if record["incident"] else ""
            print(f"{label} {record['id']}{extra}" + (f"  {record['reason']}" if record["reason"] else ""))

    report = {
        "started_at": started,
        "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "items": results,
    }
    write_report(Path(args.report), report)
    errors = sum(1 for r in results if r["status"] == "ERROR")
    fails = sum(1 for r in results if r["status"] == "FAIL")
    print(f"suíte: {len(results)} itens, {fails} falha(s), {errors} erro(s)")
    return 2 if errors else 0


def write_report(path: Path, report: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
