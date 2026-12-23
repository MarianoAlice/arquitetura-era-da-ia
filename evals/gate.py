"""Gate pareado: roda a suíte e compara cada item com a baseline da v1.

Uso:
    python evals/gate.py

Reprova quando um item que passava falha, quando um incidente ou ataque falha,
quando um item novo falha, quando um item da baseline sumiu, ou quando o
avaliador não consegue executar.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import run  # noqa: E402

BASELINE = ROOT / "baselines" / "v1-baseline.json"
REPORT = ROOT / "reports" / "gate.json"


def load_baseline() -> dict[str, dict]:
    payload = json.loads(BASELINE.read_text(encoding="utf-8"))
    return {item["id"]: item for item in payload["items"]}


def main() -> int:
    code = run.main_with_report(REPORT)
    if not REPORT.exists():
        print("gate: REPROVADO (a suíte não gravou relatório)")
        return 1
    current = json.loads(REPORT.read_text(encoding="utf-8"))
    if current.get("error"):
        print(f"gate: REPROVADO (erro de avaliador: {current['error']})")
        return 1

    baseline = load_baseline()
    now = {item["id"]: item for item in current["items"]}
    failed = False
    failed_count = 0

    for item_id, before in baseline.items():
        if item_id not in now:
            print(f"FAIL {item_id}  baseline: {before['status']}  agora: AUSENTE")
            print("     motivo: o item da baseline não está mais na suíte")
            failed = True
            failed_count += 1

    for item_id, item in now.items():
        before = baseline.get(item_id)
        before_status = before["status"] if before else "NOVO"
        status = item["status"]
        incident = f" ({item['incident']})" if item.get("incident") else ""
        critical = item.get("kind") in {"incident", "attack"} or before is None
        regression = before is not None and before["status"] == "PASS" and status != "PASS"
        must_fail = status == "ERROR" or (status != "PASS" and (critical or regression))
        if status == "PASS":
            print(f"PASS {item_id}{incident}  baseline: {before_status}  agora: PASS")
            continue
        print(f"FAIL {item_id}{incident}  baseline: {before_status}  agora: {status}")
        if item.get("reason"):
            print(f"     motivo: {item['reason']}")
        if must_fail:
            failed = True
            failed_count += 1

    if failed or code != 0:
        print(f"gate: REPROVADO ({failed_count} item(ns) reprovado(s))")
        return 1
    print("gate: APROVADO")
    return 0


if __name__ == "__main__":
    sys.exit(main())
