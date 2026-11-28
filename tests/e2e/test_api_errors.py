from uuid import uuid4
import pytest
import requests
from tests.e2e.test_fastapi_calculator import register_and_login

@pytest.fixture
def base_url(fastapi_server: str) -> str:
    return fastapi_server.rstrip("/")

@pytest.fixture
def auth_headers(base_url):
    user_data = {
        "first_name": "Error",
        "last_name": "McFailure",
        "email": f"error_{uuid4()}@example.com",
        "username": f"error_user_{uuid4()}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }
    token_data = register_and_login(base_url, user_data)
    return {"Authorization": f"Bearer {token_data['access_token']}"}


def test_create_calculation_invalid_type(base_url, auth_headers):
    payload = {"type": "modulus", "inputs": [10, 3]}
    response = requests.post(f"{base_url}/calculations",
                             json=payload, headers=auth_headers)
    assert response.status_code == 422, response.text
    assert "Type must be one of" in response.text


def test_list_calculations_without_auth_header(base_url):
    #no authorization header sent
    response = requests.get(f"{base_url}/calculations")
    assert response.status_code == 401, response.text
    assert response.json()["detail"] == "Not authenticated"


def test_list_calculations_with_invalid_token(base_url, auth_headers):
    invalid_headers = {"Authorization": "Bearer invalidtoken123"} #intentionally bad header
    response = requests.get(f"{base_url}/calculations", 
                            headers=invalid_headers)
    assert response.status_code == 401, response.text
    assert response.json()["detail"] == "Could not validate credentials"


def test_create_divide_by_zero_calculation(base_url, auth_headers):
    payload = {"type": "division", "inputs": [10, 0]}
    response = requests.post(f"{base_url}/calculations",
                             json=payload, headers=auth_headers)
    assert response.status_code == 422, response.text
    assert "Cannot divide by zero" in response.text


def test_create_calculation_with_insufficient_inputs(base_url, auth_headers):
    payload = {"type": "addition", "inputs": [10]}
    response = requests.post(f"{base_url}/calculations",
                             json=payload, headers=auth_headers)
    assert response.status_code == 422, response.text
    assert "List should have at least 2 items after validation, not 1" in response.text


def test_send_same_user_email_data_twice(base_url):
    user_data = {
        "first_name": "Duplicate",
        "last_name": "User",
        "email": f"error_{uuid4()}@example.com",
        "username": f"error_user_{uuid4()}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }
    # First registration should succeed
    response1 = requests.post(f"{base_url}/auth/register", json=user_data)
    assert response1.status_code == 201, response1.text

    # Second registration with the same email should fail
    response2 = requests.post(f"{base_url}/auth/register", json=user_data)
    assert response2.status_code == 400, response2.text
    assert "Username or email already exists" in response2.text


def test_login_with_wrong_password(base_url):
    user_data = {
        "first_name": "Wrong",
        "last_name": "Password",
        "email": f"wrongpass_{uuid4()}@example.com",
        "username": f"wrongpass_{uuid4()}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }
    #create a real user
    reg = requests.post(f"{base_url}/auth/register", json=user_data)
    assert reg.status_code == 201, reg.text

    #real user, wrong password
    login_payload = {"username": user_data["username"], "password": "WrongPass123!"}
    response = requests.post(f"{base_url}/auth/login",
                             json=login_payload)
    assert response.status_code == 401, response.text
    assert "Invalid username or password" in response.text


def test_passwords_do_not_match(base_url):
    user_data = {
        "first_name": "Mismatch",
        "last_name": "User",
        "email": f"mismatch_{uuid4()}@example.com",
        "username": f"mismatch_{uuid4()}",
        "password": "WrongPass123!",
        "confirm_password": "SecurePass123!",
    }
    response = requests.post(f"{base_url}/auth/register",
                             json=user_data)
    assert response.status_code == 422, response.text
    assert "Passwords do not match" in response.text


def test_registration_with_missing_fields(base_url):
    user_data = {
        "first_name": "Missing",
        "last_name": "Fields",
        # Missing email and username
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }
    response = requests.post(f"{base_url}/auth/register", json=user_data)
    assert response.status_code == 422, response.text
    assert "Field required" in response.text


def test_calculation_not_found(base_url, auth_headers):
    # Attempt to retrieve a calculation with a non-existent ID
    non_existent_id = str(uuid4())
    response = requests.get(f"{base_url}/calculations/{non_existent_id}",
                            headers=auth_headers)
    assert response.status_code == 404, response.text
    assert "Calculation not found" in response.text