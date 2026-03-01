"""
Example usage of the Automation Workflow API

This script demonstrates how to interact with the API programmatically.
"""

import httpx
import asyncio
from typing import Dict, Any


class WorkflowClient:
    """Client for interacting with the Automation Workflow API"""
    
    def __init__(self, base_url: str = "http://localhost:8000", api_key: str = "demo-server-key"):
        self.base_url = base_url
        self.api_key = api_key
        self.headers = {"X-API-Key": api_key}
    
    async def validate_user(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate user data"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/api/v1/users/validate",
                headers=self.headers,
                json=user_data
            )
            response.raise_for_status()
            return response.json()
    
    async def query_data(self, query: str, limit: int = 10, offset: int = 0, 
                        include_metadata: bool = False) -> Dict[str, Any]:
        """Query data from the API"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/api/v1/data/query",
                headers=self.headers,
                json={
                    "query": query,
                    "limit": limit,
                    "offset": offset,
                    "include_metadata": include_metadata
                }
            )
            response.raise_for_status()
            return response.json()
    
    async def submit_task(self, task_id: str, task_type: str, data: Dict[str, Any],
                         priority: int = 5) -> Dict[str, Any]:
        """Submit a processing task"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/api/v1/tasks/submit",
                headers=self.headers,
                json={
                    "task_id": task_id,
                    "task_type": task_type,
                    "data": data,
                    "priority": priority
                }
            )
            response.raise_for_status()
            return response.json()
    
    async def check_health(self) -> Dict[str, Any]:
        """Check system health"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/api/v1/health",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()
    
    async def get_config(self) -> Dict[str, Any]:
        """Get system configuration"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/api/v1/config",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()


async def check_server_running(base_url: str = "http://localhost:8000") -> bool:
    """Check if the API server is running"""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{base_url}/health")
            return response.status_code == 200
    except Exception:
        return False


async def main():
    """Main example function"""
    print("=" * 60)
    print("Automation Workflow API - Example Usage")
    print("=" * 60)
    print()

    # Check if server is running
    print("🔍 Checking if API server is running...")
    if not await check_server_running():
        print("❌ ERROR: API server is not running!")
        print()
        print("📝 Please start the API server first:")
        print()
        print("   Option 1: python run_server.py")
        print("   Option 2: python AutomationWorkFlow/api_server.py")
        print("   Option 3: uvicorn AutomationWorkFlow.api_server:app --reload")
        print()
        print("   Then run this script again.")
        print()
        print("=" * 60)
        return

    print("✅ API server is running!")
    print()

    # Initialize client
    client = WorkflowClient()
    
    # Example 1: Validate User
    print("1. Validating User Data...")
    print("-" * 60)
    try:
        user_result = await client.validate_user({
            "user_id": 123,
            "username": "john_doe",
            "email": "john@example.com",
            "tags": ["developer", "python", "fastapi"]
        })
        print(f"✓ User validated successfully!")
        print(f"  Username: {user_result['username']}")
        print(f"  Email: {user_result['email']}")
        print(f"  Tags: {', '.join(user_result['tags'])}")
        print(f"  Validated at: {user_result['validated_at']}")
    except Exception as e:
        print(f"✗ Failed to validate user: {e}")
    print()
    
    # Example 2: Query Data
    print("2. Querying Data...")
    print("-" * 60)
    try:
        query_result = await client.query_data(
            query="python tutorials",
            limit=20,
            offset=0,
            include_metadata=True
        )
        print(f"✓ Query executed successfully!")
        print(f"  Query: {query_result['query']}")
        print(f"  Endpoint used: {query_result['endpoint_info']['used']}")
        print(f"  Pagination: Limit={query_result['pagination']['limit']}, "
              f"Offset={query_result['pagination']['offset']}")
    except Exception as e:
        print(f"✗ Query failed: {e}")
    print()
    
    # Example 3: Submit Task
    print("3. Submitting Processing Task...")
    print("-" * 60)
    try:
        task_result = await client.submit_task(
            task_id="task-demo-001",
            task_type="analysis",
            data={
                "input_file": "data.csv",
                "operation": "statistical_analysis",
                "parameters": {
                    "method": "regression",
                    "confidence": 0.95
                }
            },
            priority=8
        )
        print(f"✓ Task submitted successfully!")
        print(f"  Task ID: {task_result['task_id']}")
        print(f"  Status: {task_result['status']}")
        print(f"  Priority: {task_result['priority']}")
        if task_result.get('endpoint_used'):
            print(f"  Endpoint used: {task_result['endpoint_used']}")
    except Exception as e:
        print(f"✗ Failed to submit task: {e}")
    print()
    
    # Example 4: Check System Health
    print("4. Checking System Health...")
    print("-" * 60)
    try:
        health_result = await client.check_health()
        print(f"✓ Health check completed!")
        print(f"  License key configured: {health_result['license_key_configured']}")
        print(f"  Endpoints status:")
        for endpoint_name, endpoint_info in health_result['endpoints'].items():
            status_icon = "✓" if endpoint_info['status'] == 'healthy' else "✗"
            print(f"    {status_icon} {endpoint_name.capitalize()}: {endpoint_info['status']}")
            print(f"       URL: {endpoint_info['url']}")
    except Exception as e:
        print(f"✗ Health check failed: {e}")
    print()
    
    # Example 5: Get Configuration
    print("5. Retrieving Configuration...")
    print("-" * 60)
    try:
        config_result = await client.get_config()
        print(f"✓ Configuration retrieved!")
        print(f"  Environment: {config_result['environment']}")
        print(f"  Primary endpoint: {config_result['primary_endpoint']}")
        print(f"  Backup endpoint: {config_result['backup_endpoint']}")
        print(f"  License key set: {config_result['license_key_set']}")
        if config_result.get('license_key_prefix'):
            print(f"  License key prefix: {config_result['license_key_prefix']}")
    except Exception as e:
        print(f"✗ Failed to get configuration: {e}")
    print()
    
    print("=" * 60)
    print("Example completed!")
    print("=" * 60)


def sync_example():
    """Synchronous example using httpx"""
    print("\nSynchronous Example:")
    print("-" * 60)
    
    base_url = "http://localhost:8000"
    headers = {"X-API-Key": "demo-server-key"}
    
    try:
        # Simple health check
        response = httpx.get(f"{base_url}/health")
        print(f"✓ Simple health check: {response.json()['status']}")
        
        # Validate user (synchronous)
        response = httpx.post(
            f"{base_url}/api/v1/users/validate",
            headers=headers,
            json={
                "user_id": 456,
                "username": "jane_smith",
                "email": "jane@example.com"
            }
        )
        result = response.json()
        print(f"✓ User validated: {result['username']} ({result['email']})")
        
    except Exception as e:
        print(f"✗ Error: {e}")


if __name__ == "__main__":
    # Run async example
    asyncio.run(main())
    
    # Run sync example
    sync_example()
