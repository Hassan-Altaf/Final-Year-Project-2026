"""Load the per-organization seed KB documents into the index (idempotent-ish).

Requires auth-service to be running (to map organization short names → ids via the
internal key). Ingests each YAML directly through the indexing pipeline, so run it
while rag-service is NOT serving — then start rag-service to load the fresh index.

Run:  python scripts/dev.py seed-kb
or:   python -m rag_service.seed_kb   (with the service dir on PYTHONPATH)
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import httpx

from cs_common.constants import SERVICES, service_base_url

from .config import get_settings
from .core.db import SessionLocal, dispose_engine
from .repositories.document_repo import DocumentRepository
from .services import indexing_service

settings = get_settings()
SEED_DIR = Path(__file__).resolve().parents[1] / "seed_kb"
AUTH_URL = service_base_url(SERVICES["auth-service"])

FILES = {
    "LESCO": "lesco.yaml",
    "WASA": "wasa.yaml",
    "SNGPL": "sngpl.yaml",
    "LWMC": "lwmc.yaml",
}


async def _fetch_orgs() -> list[dict]:
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(
            f"{AUTH_URL}/organizations", headers={"X-Internal-Key": settings.internal_api_key}
        )
        resp.raise_for_status()
        return resp.json()


async def _main() -> None:
    try:
        orgs = await _fetch_orgs()
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: could not reach auth-service at {AUTH_URL}. "
              f"Start auth-service and run the seed (`dev.py migrate` + `dev.py seed` first). {exc}")
        return

    by_short = {o["short_name"]: o for o in orgs}
    print(f"Seeding KB for {len(FILES)} organizations...")
    async with SessionLocal() as session:
        repo = DocumentRepository(session)
        for short_name, filename in FILES.items():
            org = by_short.get(short_name)
            path = SEED_DIR / filename
            if org is None:
                print(f"  skip {short_name}: organization not found in auth-service")
                continue
            if not path.exists():
                print(f"  skip {short_name}: {filename} not found")
                continue

            # Reload: remove any previously-seeded doc with this filename first, so
            # edits to the YAML take effect when the seed is re-run.
            existing = await repo.list(org_id=org["id"])
            for existing_doc in existing:
                if existing_doc.source_filename == filename:
                    await indexing_service.delete_document(session, existing_doc.id, actor_role="SYSTEM")
                    print(f"  {short_name}: removed previous {filename}")

            doc = await indexing_service.add_document(
                session,
                org_id=org["id"],
                title=f"{short_name} knowledge base",
                filename=filename,
                content_type="text/yaml",
                data=path.read_bytes(),
                actor_id=None,
                actor_role="SYSTEM",
            )
            print(f"  {short_name}: {doc.status}, {doc.chunk_count} complaint types")

    await dispose_engine()
    print("Seed KB complete.")


if __name__ == "__main__":
    asyncio.run(_main())
