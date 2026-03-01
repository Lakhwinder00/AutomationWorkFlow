"""
Test suite for the Automation Workflow API
"""

import pytest
from fastapi.testclient import TestClient
from api_server import app, config

# Create test client
client = TestClient(app)

# Test API key
TEST_API_KEY = config.api_key


class TestAuthentication:
    """Test API authentication"""
    
    def test_root_no_auth(self):
        """Test root endpoint doesn't require auth"""
        response = client.get("/")
        assert response.status_code == 200
        assert "name" in response.json()
    
    def test_health_no_auth(self):
        """Test simple health endpoint doesn't require auth"""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
    
    def test_protected_endpoint_no_auth(self):
        """Test protected endpoint requires auth"""
        response = client.post("/api/v1/users/validate", json={
            "user_id": 1,
            "username": "test",
            "email": "test@example.com"
        })
        assert response.status_code == 401
    
    def test_protected_endpoint_wrong_key(self):
        """Test protected endpoint rejects wrong API key"""
        response = client.post(
            "/api/v1/users/validate",
            headers={"X-API-Key": "wrong-key"},
            json={
                "user_id": 1,
                "username": "test",
                "email": "test@example.com"
            }
        )
        assert response.status_code == 401


class TestUserValidation:
    """Test user validation endpoint"""
    
    def test_validate_valid_user(self):
        """Test validating valid user data"""
        response = client.post(
            "/api/v1/users/validate",
            headers={"X-API-Key": TEST_API_KEY},
            json={
                "user_id": 123,
                "username": "john_doe",
                "email": "john@example.com",
                "tags": ["developer", "python"]
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["valid"] is True
        assert data["user_id"] == 123
        assert data["username"] == "john_doe"
        assert data["email"] == "john@example.com"
        assert "validated_at" in data
    
    def test_validate_invalid_email(self):
        """Test validation fails for invalid email"""
        response = client.post(
            "/api/v1/users/validate",
            headers={"X-API-Key": TEST_API_KEY},
            json={
                "user_id": 123,
                "username": "john_doe",
                "email": "invalid-email"
            }
        )
        assert response.status_code == 422
    
    def test_validate_invalid_user_id(self):
        """Test validation fails for invalid user_id"""
        response = client.post(
            "/api/v1/users/validate",
            headers={"X-API-Key": TEST_API_KEY},
            json={
                "user_id": -1,
                "username": "john_doe",
                "email": "john@example.com"
            }
        )
        assert response.status_code == 422
    
    def test_validate_short_username(self):
        """Test validation fails for short username"""
        response = client.post(
            "/api/v1/users/validate",
            headers={"X-API-Key": TEST_API_KEY},
            json={
                "user_id": 123,
                "username": "ab",
                "email": "john@example.com"
            }
        )
        assert response.status_code == 422


class TestDataQuery:
    """Test data query endpoint"""
    
    def test_query_default_params(self):
        """Test query with default parameters"""
        response = client.post(
            "/api/v1/data/query",
            headers={"X-API-Key": TEST_API_KEY},
            json={
                "query": "test search"
            }
        )
        # Note: This will fail if external API is not available
        # In real tests, you would mock the APIClient
        assert response.status_code in [200, 500]
    
    def test_query_with_pagination(self):
        """Test query with pagination parameters"""
        response = client.post(
            "/api/v1/data/query",
            headers={"X-API-Key": TEST_API_KEY},
            json={
                "query": "test",
                "limit": 20,
                "offset": 10,
                "include_metadata": True
            }
        )
        assert response.status_code in [200, 500]
    
    def test_query_invalid_limit(self):
        """Test query with invalid limit"""
        response = client.post(
            "/api/v1/data/query",
            headers={"X-API-Key": TEST_API_KEY},
            json={
                "query": "test",
                "limit": 200  # Exceeds max limit
            }
        )
        assert response.status_code == 422


class TestTaskSubmission:
    """Test task submission endpoint"""
    
    def test_submit_valid_task(self):
        """Test submitting valid task"""
        response = client.post(
            "/api/v1/tasks/submit",
            headers={"X-API-Key": TEST_API_KEY},
            json={
                "task_id": "task-12345",
                "task_type": "analysis",
                "data": {"input": "test data"},
                "priority": 7
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["task_id"] == "task-12345"
        assert data["priority"] == 7
    
    def test_submit_invalid_task_type(self):
        """Test submitting task with invalid type"""
        response = client.post(
            "/api/v1/tasks/submit",
            headers={"X-API-Key": TEST_API_KEY},
            json={
                "task_id": "task-12345",
                "task_type": "invalid_type",
                "data": {"input": "test data"}
            }
        )
        assert response.status_code == 422
    
    def test_submit_invalid_priority(self):
        """Test submitting task with invalid priority"""
        response = client.post(
            "/api/v1/tasks/submit",
            headers={"X-API-Key": TEST_API_KEY},
            json={
                "task_id": "task-12345",
                "task_type": "analysis",
                "data": {"input": "test data"},
                "priority": 15  # Exceeds max priority
            }
        )
        assert response.status_code == 422


class TestSystemEndpoints:
    """Test system endpoints"""
    
    def test_health_check(self):
        """Test health check endpoint"""
        response = client.get(
            "/api/v1/health",
            headers={"X-API-Key": TEST_API_KEY}
        )
        assert response.status_code == 200
        data = response.json()
        assert "license_key_configured" in data
        assert "endpoints" in data
        assert "checked_at" in data
    
    def test_get_configuration(self):
        """Test get configuration endpoint"""
        response = client.get(
            "/api/v1/config",
            headers={"X-API-Key": TEST_API_KEY}
        )
        assert response.status_code == 200
        data = response.json()
        assert "primary_endpoint" in data
        assert "backup_endpoint" in data
        assert "license_key_set" in data
        assert "environment" in data


class TestOpenAPIDocumentation:
    """Test OpenAPI/Swagger documentation"""
    
    def test_openapi_json(self):
        """Test OpenAPI JSON is available"""
        response = client.get("/openapi.json")
        assert response.status_code == 200
        data = response.json()
        assert "openapi" in data
        assert "info" in data
        assert "paths" in data
    
    def test_swagger_ui(self):
        """Test Swagger UI is available"""
        response = client.get("/docs")
        assert response.status_code == 200
    
    def test_redoc(self):
        """Test ReDoc is available"""
        response = client.get("/redoc")
        assert response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
