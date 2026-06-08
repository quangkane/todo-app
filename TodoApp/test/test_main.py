from TodoApp.main import app
from fastapi.testclient import TestClient
from fastapi import status
import pytest   

client = TestClient(app)

def test_return_health_check():
    response = client.get("/healthy")
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"status": "healthy"}

def test_equality():
    assert 1 == 1    

def test_boolean():
    assert True == True
    # assert False == False
    # # assert True == False
    # assert False == True
    # assert True == True
    # assert False == False
    # assert True == False
    # assert False == True
    # assert True == True
    # assert False == False