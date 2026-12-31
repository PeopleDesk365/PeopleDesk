from datetime import date
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Employee, EmploymentType, UserRole
from app.security import create_access_token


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


@pytest.fixture
async def owner_headers(client: AsyncClient) -> dict[str, str]:
    _, headers = await _create_org_and_headers(client)
    return headers


async def test_departments_require_auth(client: AsyncClient) -> None:
    assert (await client.get("/departments")).status_code == 401
    assert (await client.post("/departments", json={"name": "Engineering"})).status_code == 401


async def test_create_list_get_update_delete_department(
    client: AsyncClient, owner_headers: dict[str, str]
) -> None:
    # Create
    create_res = await client.post(
        "/departments", json={"name": "  Engineering  "}, headers=owner_headers
    )
    assert create_res.status_code == 201
    dept = create_res.json()
    assert dept["name"] == "Engineering"
    dept_id = dept["id"]

    # List
    list_res = await client.get("/departments", headers=owner_headers)
    assert list_res.status_code == 200
    assert [d["id"] for d in list_res.json()] == [dept_id]

    # Get by id
    get_res = await client.get(f"/departments/{dept_id}", headers=owner_headers)
    assert get_res.status_code == 200
    assert get_res.json()["name"] == "Engineering"

    # Update
    patch_res = await client.patch(
        f"/departments/{dept_id}", json={"name": "Platform Engineering"}, headers=owner_headers
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["name"] == "Platform Engineering"

    # Delete
    del_res = await client.delete(f"/departments/{dept_id}", headers=owner_headers)
    assert del_res.status_code == 204
    assert (await client.get(f"/departments/{dept_id}", headers=owner_headers)).status_code == 404


async def test_duplicate_department_name_is_409(
    client: AsyncClient, owner_headers: dict[str, str]
) -> None:
    assert (
        await client.post("/departments", json={"name": "Engineering"}, headers=owner_headers)
    ).status_code == 201

    # Case-insensitive duplicate on create
    dup_res = await client.post(
        "/departments", json={"name": "engineering"}, headers=owner_headers
    )
    assert dup_res.status_code == 409

    # Case-insensitive duplicate on update
    other = (
        await client.post("/departments", json={"name": "Design"}, headers=owner_headers)
    ).json()
    patch_dup = await client.patch(
        f"/departments/{other['id']}", json={"name": "ENGINEERING"}, headers=owner_headers
    )
    assert patch_dup.status_code == 409


async def test_search_and_pagination(
    client: AsyncClient, owner_headers: dict[str, str]
) -> None:
    for name in ("Engineering", "Design", "Data Engineering"):
        res = await client.post("/departments", json={"name": name}, headers=owner_headers)
        assert res.status_code == 201

    search_res = await client.get("/departments", params={"q": "eng"}, headers=owner_headers)
    assert search_res.status_code == 200
    assert [d["name"] for d in search_res.json()] == ["Engineering", "Data Engineering"]

    page_res = await client.get(
        "/departments", params={"limit": 1, "offset": 1}, headers=owner_headers
    )
    assert page_res.status_code == 200
    assert [d["name"] for d in page_res.json()] == ["Design"]


async def test_employee_role_can_read_but_cannot_mutate(client: AsyncClient) -> None:
    org_id, owner_headers = await _create_org_and_headers(client)
    dept = (
        await client.post("/departments", json={"name": "HR"}, headers=owner_headers)
    ).json()

    emp_token = create_access_token(uuid4(), org_id, UserRole.EMPLOYEE)
    emp_headers = {"Authorization": f"Bearer {emp_token}"}

    assert (await client.get("/departments", headers=emp_headers)).status_code == 200
    assert (await client.get(f"/departments/{dept['id']}", headers=emp_headers)).status_code == 200
    assert (
        await client.post("/departments", json={"name": "Sales"}, headers=emp_headers)
    ).status_code == 403
    assert (
        await client.patch(f"/departments/{dept['id']}", json={"name": "People"}, headers=emp_headers)
    ).status_code == 403
    assert (
        await client.delete(f"/departments/{dept['id']}", headers=emp_headers)
    ).status_code == 403


async def test_rls_isolates_departments_across_orgs(client: AsyncClient) -> None:
    _, org1_headers = await _create_org_and_headers(client, "Org One")
    _, org2_headers = await _create_org_and_headers(client, "Org Two")

    dept = (
        await client.post("/departments", json={"name": "Engineering"}, headers=org1_headers)
    ).json()

    # Org Two cannot see, update, or delete Org One's department
    assert (await client.get("/departments", headers=org2_headers)).json() == []
    assert (await client.get(f"/departments/{dept['id']}", headers=org2_headers)).status_code == 404
    assert (
        await client.patch(
            f"/departments/{dept['id']}", json={"name": "Hacked"}, headers=org2_headers
        )
    ).status_code == 404
    assert (
        await client.delete(f"/departments/{dept['id']}", headers=org2_headers)
    ).status_code == 404

    # Org Two can create its own "Engineering" department
    assert (
        await client.post("/departments", json={"name": "Engineering"}, headers=org2_headers)
    ).status_code == 201


async def test_delete_department_in_use_is_409(
    client: AsyncClient, session: AsyncSession
) -> None:
    org_id, owner_headers = await _create_org_and_headers(client)
    dept = (
        await client.post("/departments", json={"name": "Engineering"}, headers=owner_headers)
    ).json()

    emp = Employee(
        org_id=org_id,
        employee_code="EMP-001",
        first_name="Ada",
        department_id=UUID(dept["id"]),
        employment_type=EmploymentType.FULL_TIME,
        date_of_joining=date(2026, 1, 1),
    )
    session.add(emp)
    await session.flush()

    res = await client.delete(f"/departments/{dept['id']}", headers=owner_headers)
    assert res.status_code == 409
