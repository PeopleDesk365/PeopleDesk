from uuid import uuid4

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import UserRole
from app.repositories.user import UserRepository
from app.security import hash_password
from tests.conftest import auth_header


async def _signup_and_login(client: AsyncClient, *, suffix: str = "") -> tuple[dict, str]:
    email = f"owner-{suffix or uuid4().hex}@example.com"
    password = "correct-horse"
    signup = await client.post(
        "/auth/signup",
        json={"org_name": f"Org {suffix or uuid4().hex}", "email": email, "password": password},
    )
    assert signup.status_code == 201, signup.text
    login = await client.post("/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    return signup.json(), login.json()["access_token"]


async def test_employee_crud_happy_path(client: AsyncClient) -> None:
    _, token = await _signup_and_login(client)
    headers = auth_header(token)
    payload = {
        "employee_code": f"E-{uuid4().hex[:8]}",
        "first_name": "Jane",
        "employment_type": "full_time",
        "date_of_joining": "2024-06-01",
    }

    create = await client.post("/employees", json=payload, headers=headers)
    assert create.status_code == 201, create.text
    body = create.json()
    assert body["employee_code"] == payload["employee_code"]
    assert body["user_id"] is None
    assert body["status"] == "active"
    employee_id = body["id"]

    get_one = await client.get(f"/employees/{employee_id}", headers=headers)
    assert get_one.status_code == 200
    assert get_one.json()["first_name"] == "Jane"

    listing = await client.get("/employees", headers=headers)
    assert listing.status_code == 200
    assert any(row["id"] == employee_id for row in listing.json())

    patch = await client.patch(
        f"/employees/{employee_id}",
        json={"first_name": "Janet", "designation": "Engineer"},
        headers=headers,
    )
    assert patch.status_code == 200
    assert patch.json()["first_name"] == "Janet"

    exited = await client.delete(f"/employees/{employee_id}", headers=headers)
    assert exited.status_code == 200
    assert exited.json()["status"] == "exited"
    assert exited.json()["date_of_exit"] is not None


async def test_employee_requires_auth(client: AsyncClient) -> None:
    res = await client.post(
        "/employees",
        json={
            "employee_code": "E-001",
            "first_name": "Jane",
            "employment_type": "full_time",
            "date_of_joining": "2024-06-01",
        },
    )
    assert res.status_code == 401


async def test_employee_role_forbidden(client: AsyncClient, session: AsyncSession) -> None:
    owner, _ = await _signup_and_login(client, suffix="owner-org")
    password_hash = await hash_password("correct-horse")
    emp_email = f"employee-{uuid4().hex}@example.com"
    await UserRepository(session).create(
        org_id=owner["org_id"],
        email=emp_email,
        password_hash=password_hash,
        role=UserRole.EMPLOYEE,
    )
    await session.flush()

    login = await client.post("/auth/login", json={"email": emp_email, "password": "correct-horse"})
    assert login.status_code == 200
    res = await client.post(
        "/employees",
        json={
            "employee_code": f"E-{uuid4().hex[:8]}",
            "first_name": "Jane",
            "employment_type": "full_time",
            "date_of_joining": "2024-06-01",
        },
        headers=auth_header(login.json()["access_token"]),
    )
    assert res.status_code == 403


async def test_employee_cross_org_is_404(client: AsyncClient) -> None:
    _, token_a = await _signup_and_login(client, suffix="org-a")
    payload = {
        "employee_code": f"E-{uuid4().hex[:8]}",
        "first_name": "Jane",
        "employment_type": "full_time",
        "date_of_joining": "2024-06-01",
    }
    create = await client.post("/employees", json=payload, headers=auth_header(token_a))
    assert create.status_code == 201
    employee_id = create.json()["id"]

    _, token_b = await _signup_and_login(client, suffix="org-b")
    res = await client.get(f"/employees/{employee_id}", headers=auth_header(token_b))
    assert res.status_code == 404


async def test_duplicate_employee_code_is_409(client: AsyncClient) -> None:
    _, token = await _signup_and_login(client)
    headers = auth_header(token)
    payload = {
        "employee_code": f"E-{uuid4().hex[:8]}",
        "first_name": "Jane",
        "employment_type": "full_time",
        "date_of_joining": "2024-06-01",
    }
    assert (await client.post("/employees", json=payload, headers=headers)).status_code == 201

    dup = await client.post("/employees", json=payload, headers=headers)
    assert dup.status_code == 409
