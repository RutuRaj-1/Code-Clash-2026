"""Non-bypassing live official-source verification prioritizing the 14 workflow bundles."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ingestion.fetcher import SafeHttpFetcher  # noqa: E402

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def main() -> int:
    schemes: List[Dict[str, Any]] = []
    for path in sorted((DATA_DIR / "schemes").glob("*.json")):
        schemes.extend(json.loads(path.read_text(encoding="utf-8")))

    workflow_schemes = [s for s in schemes if s.get("rule_group_id")]
    sources_by_sv: Dict[str, str] = {}
    sv_list: List[Dict[str, Any]] = []
    for path in sorted((DATA_DIR / "source_versions").glob("*.json")):
        sv_list.extend(json.loads(path.read_text(encoding="utf-8")))
    for sv in sv_list:
        sources_by_sv[sv["source_version_id"]] = sv["source_id"]

    src_map: Dict[str, Dict[str, Any]] = {}
    for path in sorted((DATA_DIR / "sources").glob("*.json")):
        for src in json.loads(path.read_text(encoding="utf-8")):
            src_map[src["source_id"]] = src

    fetcher = SafeHttpFetcher(timeout_seconds=8.0)
    results: List[Dict[str, Any]] = []
    status_counts: Dict[str, int] = {}

    for sch in workflow_schemes:
        sv_id = sch["source_version_ids"][0]
        src_id = sources_by_sv[sv_id]
        url = src_map[src_id]["official_url"]
        res = fetcher.fetch(url, rate_limit_seconds=0.2)
        status_counts[res.status] = status_counts.get(res.status, 0) + 1
        results.append(
            {
                "scheme_id": sch["scheme_id"],
                "sector": sch["sector"],
                "source_id": src_id,
                "url": url,
                "fetch_status": res.status,
                "http_status": res.http_status,
                "live_sha256": res.content_sha256 or None,
                "detail": res.detail,
            }
        )

    summary = {
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "priority_workflows_checked": len(results),
        "status_counts": status_counts,
        "results": results,
    }
    (DATA_DIR / "reports" / "live_workflow_verification.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
