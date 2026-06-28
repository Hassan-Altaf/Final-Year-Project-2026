"""Idempotent seed: 4 pilot organizations, a default admin, one officer per org.

Run:  python -m auth_service.seed   (with the service dir on PYTHONPATH)
or:   python scripts/dev.py seed    (from the repo root)
"""

from __future__ import annotations

import asyncio

from .core.db import SessionLocal, dispose_engine
from .core.roles import UserRole
from .core.security import hash_password
from .models.organization import Organization
from .models.user import User
from .repositories.organization_repo import OrganizationRepository
from .repositories.user_repo import UserRepository

ADMIN_PASSWORD = "Admin@12345"  # noqa: S105 - dev seed credential, printed for local use
OFFICER_PASSWORD = "Officer@12345"  # noqa: S105
FIELD_TEAM_PASSWORD = "Field@12345"  # noqa: S105

# Field teams seeded per organization (for assignment, FR-24).
FIELD_TEAMS = ["Alpha", "Bravo"]

ORGANIZATIONS = [
    {"name": "Electric Supply Company", "short_name": "LESCO", "domain": "Electricity", "helpline": "118"},
    {"name": "Water and Sanitation Agency", "short_name": "WASA", "domain": "Water & Sewerage", "helpline": "1334"},
    {"name": "Gas Pipelines Company", "short_name": "SNGPL", "domain": "Natural Gas", "helpline": "1199"},
    {"name": "Waste Management Company", "short_name": "LWMC", "domain": "Solid Waste", "helpline": "1139"},
]


async def _seed() -> list[str]:
    created: list[str] = []
    async with SessionLocal() as session:
        org_repo = OrganizationRepository(session)
        user_repo = UserRepository(session)

        orgs: dict[str, Organization] = {}
        for spec in ORGANIZATIONS:
            org = await org_repo.get_by_short_name(spec["short_name"])
            if org is None:
                org = Organization(**spec)
                await org_repo.add(org)
                created.append(f"org {spec['short_name']}")
            orgs[spec["short_name"]] = org
        await session.commit()

        # Default admin
        admin_email = "admin@cms.gov.pk"
        if await user_repo.get_by_email(admin_email) is None:
            await user_repo.add(
                User(
                    name="System Administrator",
                    email=admin_email,
                    password_hash=hash_password(ADMIN_PASSWORD),
                    role=UserRole.ADMIN.value,
                    org_id=None,
                    is_active=True,
                )
            )
            created.append(f"admin {admin_email}")

        # One officer per organization
        officers: list[tuple[str, str]] = []
        for short_name, org in orgs.items():
            email = f"officer.{short_name.lower()}@cms.gov.pk"
            officers.append((short_name, email))
            if await user_repo.get_by_email(email) is None:
                await user_repo.add(
                    User(
                        name=f"{short_name} Officer",
                        email=email,
                        password_hash=hash_password(OFFICER_PASSWORD),
                        role=UserRole.AUTHORITY_OFFICER.value,
                        org_id=org.id,
                        is_active=True,
                    )
                )
                created.append(f"officer {email}")

        # Field teams per organization (for assignment).
        for short_name, org in orgs.items():
            for squad in FIELD_TEAMS:
                email = f"team.{short_name.lower()}.{squad.lower()}@cms.gov.pk"
                if await user_repo.get_by_email(email) is None:
                    await user_repo.add(
                        User(
                            name=f"{short_name} Field Team {squad}",
                            email=email,
                            password_hash=hash_password(FIELD_TEAM_PASSWORD),
                            role=UserRole.FIELD_TEAM.value,
                            org_id=org.id,
                            is_active=True,
                        )
                    )
                    created.append(f"team {email}")
        await session.commit()

    _print_summary(created)
    return created


def _print_summary(created: list[str]) -> None:
    print("\n" + "=" * 60)
    print("  SEED COMPLETE")
    print("=" * 60)
    if created:
        print("  Created: " + ", ".join(created))
    else:
        print("  Nothing new — all records already existed (idempotent).")
    print("\n  Login credentials (change before any real deployment):")
    print(f"    ADMIN     admin@cms.gov.pk            {ADMIN_PASSWORD}")
    for spec in ORGANIZATIONS:
        sn = spec["short_name"]
        print(f"    OFFICER   officer.{sn.lower()}@cms.gov.pk".ljust(46) + OFFICER_PASSWORD)
    print("=" * 60 + "\n")


async def _main() -> None:
    try:
        await _seed()
    finally:
        await dispose_engine()


if __name__ == "__main__":
    asyncio.run(_main())
