from datetime import date
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import UserRole
from app.repositories.user import UserRepository
from app.security import create_access_token, hash_password


async def _create_org_and_headers(
    client: AsyncClient, org_name: str = "Acme Corp"
) -> tuple[UUID, dict[str, str]]:
    res = await client.post(
        "/auth/signup",
        json={
            "org_name": org_name,
            "email": f"owner-{uuid4().hex}@example.com",
            "password": "correct-horse",
        },
    )
    assert res.status_code == 201
    body = res.json()
    token = create_access_token(UUID(body["id"]), UUID(body["org_id"]), UserRole.OWNER)
    return UUID(body["org_id"]), {"Authorization": f"Bearer {token}"}


def _employee_payload(*, suffix: str | None = None, **overrides: object) -> dict[str, object]:
    tag = suffix or uuid4().hex[:6]
    code = f"E{tag}"[:8]
    if len(code) < 4:
        code = code.ljust(4, "0")
    payload: dict[str, object] = {
        "employee_code": code,
        "first_name": "Jane",
        "last_name": "Doe",
        "work_email": f"jane-{uuid4().hex[:8]}@example.com",
        "phone": "+1-555-0100",
        "designation": "Senior Engineer",
    }
    payload.update(overrides)
    return payload


@pytest.fixture
async def owner_headers(client: AsyncClient) -> dict[str, str]:
    _, headers = await _create_org_and_headers(client)
    return headers


async def test_create_employee_minimal_defaults(
    client: AsyncClient, owner_headers: dict[str, str]
) -> None:
    payload = _employee_payload()
    res = await client.post("/employees", json=payload, headers=owner_headers)
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["employee_code"] == payload["employee_code"]
    assert body["work_email"] == payload["work_email"]
    assert body["status"] == "active"
    assert body["employment_type"] == "full_time"
    assert body["date_of_exit"] is None
    assert body["user_id"] is None
    assert body["department_id"] is None
    assert body["manager_id"] is None
    assert body["date_of_joining"] == date.today().isoformat()


async def test_create_employee_with_optional_fields(
    client: AsyncClient, owner_headers: dict[str, str], session: AsyncSession
) -> None:
    dept = (
        await client.post("/departments", json={"name": "Engineering"}, headers=owner_headers)
    ).json()

    manager_payload = _employee_payload(suffix="mgr")
    manager_res = await client.post("/employees", json=manager_payload, headers=owner_headers)
    assert manager_res.status_code == 201
    manager_id = manager_res.json()["id"]

    org_id = UUID(manager_res.json()["org_id"])

    password_hash = await hash_password("correct-horse")
    portal_email = f"portal-{uuid4().hex}@example.com"
    portal_user = await UserRepository(session).create(
        org_id=org_id,
        email=portal_email,
        password_hash=password_hash,
        role=UserRole.EMPLOYEE,
    )
    await session.flush()

    payload = _employee_payload(
        employment_type="contract",
        date_of_joining="2025-06-01",
        department_id=dept["id"],
        manager_id=manager_id,
        user_id=str(portal_user.id),
        work_email=f"linked-{uuid4().hex}@example.com",
    )
    res = await client.post("/employees", json=payload, headers=owner_headers)
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["employment_type"] == "contract"
    assert body["date_of_joining"] == "2025-06-01"
    assert body["department_id"] == dept["id"]
    assert body["manager_id"] == manager_id
    assert body["user_id"] == str(portal_user.id)


async def test_create_employee_requires_auth(client: AsyncClient) -> None:
    res = await client.post("/employees", json=_employee_payload())
    assert res.status_code == 401


async def test_create_employee_forbidden_for_employee_role(
    client: AsyncClient, session: AsyncSession
) -> None:
    org_id, _ = await _create_org_and_headers(client)
    password_hash = await hash_password("correct-horse")
    emp_email = f"employee-{uuid4().hex}@example.com"
    await UserRepository(session).create(
        org_id=org_id,
        email=emp_email,
        password_hash=password_hash,
        role=UserRole.EMPLOYEE,
    )
    await session.flush()
    token = create_access_token(uuid4(), org_id, UserRole.EMPLOYEE)
    res = await client.post(
        "/employees",
        json=_employee_payload(),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 403


async def test_create_employee_invalid_department(client: AsyncClient, owner_headers: dict) -> None:
    payload = _employee_payload(department_id=str(uuid4()))
    res = await client.post("/employees", json=payload, headers=owner_headers)
    assert res.status_code == 404


async def test_create_employee_invalid_manager(client: AsyncClient, owner_headers: dict) -> None:
    payload = _employee_payload(manager_id=str(uuid4()))
    res = await client.post("/employees", json=payload, headers=owner_headers)
    assert res.status_code == 404


async def test_create_employee_invalid_user(
    client: AsyncClient, owner_headers: dict[str, str]
) -> None:
    payload = _employee_payload(user_id=str(uuid4()))
    res = await client.post("/employees", json=payload, headers=owner_headers)
    assert res.status_code == 404


async def test_create_employee_duplicate_code(client: AsyncClient, owner_headers: dict) -> None:
    payload = _employee_payload()
    assert (await client.post("/employees", json=payload, headers=owner_headers)).status_code == 201
    payload["work_email"] = f"other-{uuid4().hex}@example.com"
    res = await client.post("/employees", json=payload, headers=owner_headers)
    assert res.status_code == 409


async def test_create_employee_work_email_matches_user_login(client: AsyncClient) -> None:
    login_email = f"login-{uuid4().hex}@example.com"
    signup = await client.post(
        "/auth/signup",
        json={
            "org_name": "Email Org",
            "email": login_email,
            "password": "correct-horse",
        },
    )
    body = signup.json()
    token = create_access_token(UUID(body["id"]), UUID(body["org_id"]), UserRole.OWNER)
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.post(
        "/employees",
        json=_employee_payload(work_email=login_email),
        headers=headers,
    )
    assert res.status_code == 409


async def test_create_employee_work_email_unique_across_orgs(client: AsyncClient) -> None:
    email = f"shared-{uuid4().hex}@example.com"
    _, headers_a = await _create_org_and_headers(client, "Org A")
    assert (
        await client.post(
            "/employees", json=_employee_payload(work_email=email), headers=headers_a
        )
    ).status_code == 201

    _, headers_b = await _create_org_and_headers(client, "Org B")
    res = await client.post(
        "/employees", json=_employee_payload(work_email=email), headers=headers_b
    )
    assert res.status_code == 409


async def test_create_employee_rejects_status_in_body(
    client: AsyncClient, owner_headers: dict
) -> None:
    res = await client.post(
        "/employees",
        json={**_employee_payload(), "status": "exited"},
        headers=owner_headers,
    )
    assert res.status_code == 422


async def test_create_employee_missing_required_field(
    client: AsyncClient, owner_headers: dict
) -> None:
    payload = _employee_payload()
    del payload["last_name"]
    res = await client.post("/employees", json=payload, headers=owner_headers)
    assert res.status_code == 422


async def test_create_employee_explicit_null_optional_fields(
    client: AsyncClient, owner_headers: dict[str, str]
) -> None:
    """Explicit null on optional fields is allowed and matches omit (server defaults)."""
    res = await client.post(
        "/employees",
        json={
            **_employee_payload(),
            "employment_type": None,
            "date_of_joining": None,
            "department_id": None,
            "manager_id": None,
            "user_id": None,
        },
        headers=owner_headers,
    )
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["employment_type"] == "full_time"
    assert body["date_of_joining"] == date.today().isoformat()
    assert body["department_id"] is None
    assert body["manager_id"] is None
    assert body["user_id"] is None


async def test_create_employee_rejects_invalid_employment_type(
    client: AsyncClient, owner_headers: dict
) -> None:
    res = await client.post(
        "/employees",
        json={**_employee_payload(), "employment_type": "fulltime"},
        headers=owner_headers,
    )
    assert res.status_code == 422


async def test_create_employee_rejects_name_with_whitespace(
    client: AsyncClient, owner_headers: dict
) -> None:
    res = await client.post(
        "/employees",
        json={**_employee_payload(), "first_name": "Jan et"},
        headers=owner_headers,
    )
    assert res.status_code == 422


async def test_create_employee_rejects_invalid_employee_code(
    client: AsyncClient, owner_headers: dict
) -> None:
    res = await client.post(
        "/employees",
        json={**_employee_payload(), "employee_code": "E 001"},
        headers=owner_headers,
    )
    assert res.status_code == 422


async def test_create_employee_rejects_bad_designation_spacing(
    client: AsyncClient, owner_headers: dict
) -> None:
    res = await client.post(
        "/employees",
        json={**_employee_payload(), "designation": "Senior  Engineer"},
        headers=owner_headers,
    )
    assert res.status_code == 422