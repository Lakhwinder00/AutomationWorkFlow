"""
FastMCP Server Demo Application

This application demonstrates:
- FastMCP server setup
- Pydantic input models for validation
- REST-based API calls
- Primary/backup endpoint failover
- Environment-variable license key handling
"""

import os
import logging
from typing import Optional, List
from datetime import datetime
import httpx
from pydantic import BaseModel, Field, validator
from mcp.server.fastmcp import FastMCP

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ============================================================================
# Pydantic Input Models
# ============================================================================

class UserRequest(BaseModel):
    """Input model for user data validation"""
    user_id: int = Field(..., ge=1, description="User ID must be positive")
    username: str = Field(..., min_length=3, max_length=50, description="Username (3-50 characters)")
    email: str = Field(..., regex=r'^[\w\.-]+@[\w\.-]+\.\w+$', description="Valid email address")
    tags: Optional[List[str]] = Field(default=None, max_items=10, description="Optional tags (max 10)")
    
    @validator('username')
    def username_alphanumeric(cls, v):
        if not v.replace('_', '').replace('-', '').isalnum():
            raise ValueError('Username must be alphanumeric (with _ or - allowed)')
        return v

    class Config:
        schema_extra = {
            "example": {
                "user_id": 123,
                "username": "john_doe",
                "email": "john@example.com",
                "tags": ["developer", "python"]
            }
        }


class DataQuery(BaseModel):
    """Input model for data query requests"""
    query: str = Field(..., min_length=1, max_length=500, description="Search query")
    limit: int = Field(default=10, ge=1, le=100, description="Maximum results to return")
    offset: int = Field(default=0, ge=0, description="Number of results to skip")
    include_metadata: bool = Field(default=False, description="Include metadata in response")

    class Config:
        schema_extra = {
            "example": {
                "query": "search term",
                "limit": 20,
                "offset": 0,
                "include_metadata": True
            }
        }


class ProcessingTask(BaseModel):
    """Input model for processing tasks"""
    task_id: str = Field(..., min_length=1, description="Unique task identifier")
    task_type: str = Field(..., pattern=r'^(analysis|transformation|validation)$', description="Type of task")
    data: dict = Field(..., description="Task payload data")
    priority: int = Field(default=5, ge=1, le=10, description="Task priority (1-10)")
    
    class Config:
        schema_extra = {
            "example": {
                "task_id": "task-12345",
                "task_type": "analysis",
                "data": {"input": "sample data"},
                "priority": 7
            }
        }


# ============================================================================
# Endpoint Configuration and Failover Logic
# ============================================================================

class EndpointConfig:
    """Configuration for primary and backup endpoints"""
    
    def __init__(self):
        self.primary_endpoint = os.getenv(
            'PRIMARY_API_ENDPOINT',
            'https://api.primary-service.com'
        )
        self.backup_endpoint = os.getenv(
            'BACKUP_API_ENDPOINT',
            'https://api.backup-service.com'
        )
        self.license_key = os.getenv('API_LICENSE_KEY')
        
        if not self.license_key:
            logger.warning("API_LICENSE_KEY not found in environment variables")
            self.license_key = "demo-key-12345"
        
        logger.info(f"Primary endpoint: {self.primary_endpoint}")
        logger.info(f"Backup endpoint: {self.backup_endpoint}")
    
    def get_headers(self) -> dict:
        """Generate headers with license key"""
        return {
            'Authorization': f'Bearer {self.license_key}',
            'Content-Type': 'application/json',
            'User-Agent': 'FastMCP-Demo/1.0'
        }


class APIClient:
    """REST API client with primary/backup failover"""
    
    def __init__(self, config: EndpointConfig):
        self.config = config
        self.timeout = httpx.Timeout(10.0, connect=5.0)
    
    async def make_request(
        self,
        path: str,
        method: str = 'GET',
        data: Optional[dict] = None
    ) -> dict:
        """
        Make API request with automatic failover
        
        Args:
            path: API endpoint path
            method: HTTP method (GET, POST, etc.)
            data: Request payload
            
        Returns:
            Response data as dictionary
        """
        endpoints = [self.config.primary_endpoint, self.config.backup_endpoint]
        last_error = None
        
        for idx, endpoint in enumerate(endpoints):
            try:
                url = f"{endpoint}/{path.lstrip('/')}"
                endpoint_type = "primary" if idx == 0 else "backup"
                
                logger.info(f"Attempting {method} request to {endpoint_type} endpoint: {url}")
                
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    if method.upper() == 'GET':
                        response = await client.get(
                            url,
                            headers=self.config.get_headers()
                        )
                    elif method.upper() == 'POST':
                        response = await client.post(
                            url,
                            headers=self.config.get_headers(),
                            json=data
                        )
                    else:
                        raise ValueError(f"Unsupported HTTP method: {method}")
                    
                    response.raise_for_status()
                    logger.info(f"Successfully connected to {endpoint_type} endpoint")
                    
                    return {
                        'success': True,
                        'endpoint_used': endpoint_type,
                        'status_code': response.status_code,
                        'data': response.json() if response.content else {},
                        'timestamp': datetime.utcnow().isoformat()
                    }
                    
            except httpx.HTTPError as e:
                last_error = e
                endpoint_type = "primary" if idx == 0 else "backup"
                logger.warning(f"{endpoint_type} endpoint failed: {str(e)}")
                
                if idx == len(endpoints) - 1:
                    logger.error("All endpoints failed")
                    raise Exception(f"All endpoints failed. Last error: {str(last_error)}")
                
                logger.info("Failing over to backup endpoint...")
                continue
        
        raise Exception("Failed to connect to any endpoint")


# ============================================================================
# FastMCP Server Setup
# ============================================================================

mcp = FastMCP("Automation Workflow Demo")

config = EndpointConfig()
api_client = APIClient(config)


@mcp.tool()
async def validate_user(user_data: UserRequest) -> dict:
    """
    Validate and process user data
    
    Args:
        user_data: User information to validate
        
    Returns:
        Validation result with user details
    """
    logger.info(f"Validating user: {user_data.username}")
    
    return {
        'valid': True,
        'user_id': user_data.user_id,
        'username': user_data.username,
        'email': user_data.email,
        'tags': user_data.tags or [],
        'validated_at': datetime.utcnow().isoformat()
    }


@mcp.tool()
async def query_data(query_params: DataQuery) -> dict:
    """
    Query data from API with failover support
    
    Args:
        query_params: Query parameters including search query and pagination
        
    Returns:
        Query results from API
    """
    logger.info(f"Executing query: {query_params.query}")
    
    try:
        result = await api_client.make_request(
            path='/api/v1/data/query',
            method='POST',
            data={
                'query': query_params.query,
                'limit': query_params.limit,
                'offset': query_params.offset,
                'include_metadata': query_params.include_metadata
            }
        )
        
        return {
            'query': query_params.query,
            'results': result.get('data', {}),
            'endpoint_info': {
                'used': result.get('endpoint_used'),
                'status': result.get('status_code')
            },
            'pagination': {
                'limit': query_params.limit,
                'offset': query_params.offset
            }
        }
        
    except Exception as e:
        logger.error(f"Query failed: {str(e)}")
        return {
            'error': str(e),
            'query': query_params.query,
            'success': False
        }


@mcp.tool()
async def submit_task(task: ProcessingTask) -> dict:
    """
    Submit a processing task to the API
    
    Args:
        task: Task details including type and data
        
    Returns:
        Task submission result
    """
    logger.info(f"Submitting task: {task.task_id} (type: {task.task_type})")
    
    try:
        result = await api_client.make_request(
            path='/api/v1/tasks/submit',
            method='POST',
            data={
                'task_id': task.task_id,
                'task_type': task.task_type,
                'data': task.data,
                'priority': task.priority,
                'submitted_at': datetime.utcnow().isoformat()
            }
        )
        
        return {
            'task_id': task.task_id,
            'status': 'submitted',
            'endpoint_used': result.get('endpoint_used'),
            'priority': task.priority,
            'timestamp': result.get('timestamp')
        }
        
    except Exception as e:
        logger.error(f"Task submission failed: {str(e)}")
        return {
            'task_id': task.task_id,
            'status': 'failed',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }


@mcp.tool()
async def check_system_health() -> dict:
    """
    Check health of primary and backup endpoints
    
    Returns:
        Health status of all configured endpoints
    """
    logger.info("Checking system health...")
    
    health_status = {
        'license_key_configured': bool(config.license_key),
        'endpoints': {},
        'checked_at': datetime.utcnow().isoformat()
    }
    
    for endpoint_name, endpoint_url in [
        ('primary', config.primary_endpoint),
        ('backup', config.backup_endpoint)
    ]:
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
                response = await client.get(
                    f"{endpoint_url}/health",
                    headers=config.get_headers()
                )
                health_status['endpoints'][endpoint_name] = {
                    'url': endpoint_url,
                    'status': 'healthy' if response.status_code == 200 else 'degraded',
                    'response_code': response.status_code
                }
        except Exception as e:
            health_status['endpoints'][endpoint_name] = {
                'url': endpoint_url,
                'status': 'unreachable',
                'error': str(e)
            }
    
    return health_status


@mcp.tool()
async def get_configuration() -> dict:
    """
    Get current configuration (without sensitive data)
    
    Returns:
        Current system configuration
    """
    return {
        'primary_endpoint': config.primary_endpoint,
        'backup_endpoint': config.backup_endpoint,
        'license_key_set': bool(config.license_key),
        'license_key_prefix': config.license_key[:8] + '...' if config.license_key else None,
        'environment': os.getenv('ENVIRONMENT', 'development')
    }


def main():
    """Main entry point for the application"""
    logger.info("=" * 60)
    logger.info("FastMCP Automation Workflow Demo Server")
    logger.info("=" * 60)
    logger.info("")
    logger.info("Features enabled:")
    logger.info("  ✓ FastMCP Server")
    logger.info("  ✓ Pydantic Input Models")
    logger.info("  ✓ REST-based API Calls")
    logger.info("  ✓ Primary/Backup Endpoint Failover")
    logger.info("  ✓ Environment-Variable License Key Handling")
    logger.info("")
    logger.info("Available tools:")
    logger.info("  - validate_user: Validate user data with Pydantic models")
    logger.info("  - query_data: Query API with failover support")
    logger.info("  - submit_task: Submit processing tasks")
    logger.info("  - check_system_health: Check endpoint health")
    logger.info("  - get_configuration: View current configuration")
    logger.info("")
    logger.info("Environment variables:")
    logger.info(f"  PRIMARY_API_ENDPOINT: {config.primary_endpoint}")
    logger.info(f"  BACKUP_API_ENDPOINT: {config.backup_endpoint}")
    logger.info(f"  API_LICENSE_KEY: {'SET' if config.license_key else 'NOT SET'}")
    logger.info("")
    logger.info("Starting server...")
    logger.info("=" * 60)
    
    mcp.run()


if __name__ == "__main__":
    main()
