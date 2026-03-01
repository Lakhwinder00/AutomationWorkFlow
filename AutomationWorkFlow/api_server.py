"""
FastAPI REST API Server with Swagger Documentation

This provides a REST API wrapper around the MCP tools with full Swagger/OpenAPI documentation
"""

from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional, List
import os
import logging
from datetime import datetime
import httpx
from pydantic import BaseModel, Field

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Automation Workflow API",
    description="""
## FastMCP Server Demo Application

This API demonstrates:
- **Pydantic input models** for request validation
- **REST-based API calls** with proper error handling
- **Primary/backup endpoint failover** for high availability
- **Environment-variable license key handling** for security

### Features:
- ✅ User validation with comprehensive data checks
- ✅ Data querying with pagination support
- ✅ Task submission with priority handling
- ✅ System health monitoring
- ✅ Configuration management

### Authentication:
All endpoints require an API key passed in the `X-API-Key` header.
    """,
    version="1.0.0",
    contact={
        "name": "API Support",
        "email": "support@example.com",
    },
    license_info={
        "name": "MIT",
    },
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Pydantic Models
# ============================================================================

class UserRequest(BaseModel):
    """User data validation model"""
    user_id: int = Field(..., ge=1, description="User ID must be positive", example=123)
    username: str = Field(..., min_length=3, max_length=50, description="Username (3-50 characters)", example="john_doe")
    email: str = Field(..., pattern=r'^[\w\.-]+@[\w\.-]+\.\w+$', description="Valid email address", example="john@example.com")
    tags: Optional[List[str]] = Field(default=None, max_items=10, description="Optional tags (max 10)", example=["developer", "python"])


class UserResponse(BaseModel):
    """User validation response"""
    valid: bool = Field(..., description="Validation status")
    user_id: int = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    email: str = Field(..., description="Email address")
    tags: List[str] = Field(..., description="User tags")
    validated_at: str = Field(..., description="Validation timestamp")


class DataQuery(BaseModel):
    """Data query request model"""
    query: str = Field(..., min_length=1, max_length=500, description="Search query", example="search term")
    limit: int = Field(default=10, ge=1, le=100, description="Maximum results to return", example=20)
    offset: int = Field(default=0, ge=0, description="Number of results to skip", example=0)
    include_metadata: bool = Field(default=False, description="Include metadata in response", example=True)


class QueryResponse(BaseModel):
    """Data query response model"""
    query: str = Field(..., description="Original query")
    results: dict = Field(..., description="Query results")
    endpoint_info: dict = Field(..., description="Information about endpoint used")
    pagination: dict = Field(..., description="Pagination details")


class ProcessingTask(BaseModel):
    """Processing task submission model"""
    task_id: str = Field(..., min_length=1, description="Unique task identifier", example="task-12345")
    task_type: str = Field(..., pattern=r'^(analysis|transformation|validation)$', description="Type of task", example="analysis")
    data: dict = Field(..., description="Task payload data", example={"input": "sample data"})
    priority: int = Field(default=5, ge=1, le=10, description="Task priority (1-10)", example=7)


class TaskResponse(BaseModel):
    """Task submission response model"""
    task_id: str = Field(..., description="Task identifier")
    status: str = Field(..., description="Task status")
    endpoint_used: Optional[str] = Field(None, description="Endpoint that processed the task")
    priority: int = Field(..., description="Task priority")
    timestamp: Optional[str] = Field(None, description="Submission timestamp")
    error: Optional[str] = Field(None, description="Error message if failed")


class HealthResponse(BaseModel):
    """System health check response"""
    license_key_configured: bool = Field(..., description="Whether license key is configured")
    endpoints: dict = Field(..., description="Health status of all endpoints")
    checked_at: str = Field(..., description="Health check timestamp")


class ConfigResponse(BaseModel):
    """System configuration response"""
    primary_endpoint: str = Field(..., description="Primary API endpoint URL")
    backup_endpoint: str = Field(..., description="Backup API endpoint URL")
    license_key_set: bool = Field(..., description="Whether license key is set")
    license_key_prefix: Optional[str] = Field(None, description="First 8 characters of license key")
    environment: str = Field(..., description="Current environment")


class ErrorResponse(BaseModel):
    """Error response model"""
    detail: str = Field(..., description="Error message")
    timestamp: str = Field(..., description="Error timestamp")


# ============================================================================
# Configuration
# ============================================================================

class EndpointConfig:
    """Configuration for primary and backup endpoints"""
    
    def __init__(self):
        self.primary_endpoint = os.getenv('PRIMARY_API_ENDPOINT', 'https://api.primary-service.com')
        self.backup_endpoint = os.getenv('BACKUP_API_ENDPOINT', 'https://api.backup-service.com')
        self.license_key = os.getenv('API_LICENSE_KEY', 'demo-key-12345')
        self.api_key = os.getenv('SERVER_API_KEY', 'demo-server-key')
    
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
    
    async def make_request(self, path: str, method: str = 'GET', data: Optional[dict] = None) -> dict:
        """Make API request with automatic failover"""
        endpoints = [self.config.primary_endpoint, self.config.backup_endpoint]
        last_error = None
        
        for idx, endpoint in enumerate(endpoints):
            try:
                url = f"{endpoint}/{path.lstrip('/')}"
                endpoint_type = "primary" if idx == 0 else "backup"
                
                logger.info(f"Attempting {method} request to {endpoint_type} endpoint: {url}")
                
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    if method.upper() == 'GET':
                        response = await client.get(url, headers=self.config.get_headers())
                    elif method.upper() == 'POST':
                        response = await client.post(url, headers=self.config.get_headers(), json=data)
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


# Initialize configuration and client
config = EndpointConfig()
api_client = APIClient(config)


# ============================================================================
# Authentication
# ============================================================================

async def verify_api_key(x_api_key: str = Header(..., description="API Key for authentication")):
    """Verify API key from header"""
    if x_api_key != config.api_key:
        raise HTTPException(status_code=401, detail="Invalid API Key")
    return x_api_key


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/",
    summary="Root endpoint",
    description="Get API information and available endpoints",
    tags=["Info"]
)
async def root():
    """Root endpoint with API information"""
    return {
        "name": "Automation Workflow API",
        "version": "1.0.0",
        "description": "FastMCP Server Demo with Swagger Documentation",
        "endpoints": {
            "validate_user": "/api/v1/users/validate",
            "query_data": "/api/v1/data/query",
            "submit_task": "/api/v1/tasks/submit",
            "health": "/api/v1/health",
            "config": "/api/v1/config"
        },
        "docs": "/docs",
        "openapi": "/openapi.json"
    }


@app.post("/api/v1/users/validate",
    response_model=UserResponse,
    summary="Validate user data",
    description="Validate user information using Pydantic models with comprehensive validation rules",
    tags=["Users"],
    responses={
        200: {"description": "User data validated successfully"},
        401: {"description": "Invalid API key", "model": ErrorResponse},
        422: {"description": "Validation error", "model": ErrorResponse}
    }
)
async def validate_user(
    user_data: UserRequest,
    api_key: str = Depends(verify_api_key)
) -> UserResponse:
    """Validate and process user data"""
    logger.info(f"Validating user: {user_data.username}")
    
    return UserResponse(
        valid=True,
        user_id=user_data.user_id,
        username=user_data.username,
        email=user_data.email,
        tags=user_data.tags or [],
        validated_at=datetime.utcnow().isoformat()
    )


@app.post("/api/v1/data/query",
    response_model=QueryResponse,
    summary="Query data",
    description="Query data from API with automatic failover support and pagination",
    tags=["Data"],
    responses={
        200: {"description": "Query executed successfully"},
        401: {"description": "Invalid API key", "model": ErrorResponse},
        500: {"description": "Query failed", "model": ErrorResponse}
    }
)
async def query_data(
    query_params: DataQuery,
    api_key: str = Depends(verify_api_key)
) -> QueryResponse:
    """Query data from API with failover support"""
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
        
        return QueryResponse(
            query=query_params.query,
            results=result.get('data', {}),
            endpoint_info={
                'used': result.get('endpoint_used'),
                'status': result.get('status_code')
            },
            pagination={
                'limit': query_params.limit,
                'offset': query_params.offset
            }
        )
        
    except Exception as e:
        logger.error(f"Query failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/tasks/submit",
    response_model=TaskResponse,
    summary="Submit processing task",
    description="Submit a processing task to the API with priority handling",
    tags=["Tasks"],
    responses={
        200: {"description": "Task submitted successfully"},
        401: {"description": "Invalid API key", "model": ErrorResponse},
        500: {"description": "Task submission failed", "model": ErrorResponse}
    }
)
async def submit_task(
    task: ProcessingTask,
    api_key: str = Depends(verify_api_key)
) -> TaskResponse:
    """Submit a processing task to the API"""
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
        
        return TaskResponse(
            task_id=task.task_id,
            status='submitted',
            endpoint_used=result.get('endpoint_used'),
            priority=task.priority,
            timestamp=result.get('timestamp')
        )
        
    except Exception as e:
        logger.error(f"Task submission failed: {str(e)}")
        return TaskResponse(
            task_id=task.task_id,
            status='failed',
            priority=task.priority,
            timestamp=datetime.utcnow().isoformat(),
            error=str(e)
        )


@app.get("/api/v1/health",
    response_model=HealthResponse,
    summary="System health check",
    description="Check health status of primary and backup endpoints",
    tags=["System"],
    responses={
        200: {"description": "Health status retrieved successfully"},
        401: {"description": "Invalid API key", "model": ErrorResponse}
    }
)
async def check_health(api_key: str = Depends(verify_api_key)) -> HealthResponse:
    """Check health of primary and backup endpoints"""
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
    
    return HealthResponse(**health_status)


@app.get("/api/v1/config",
    response_model=ConfigResponse,
    summary="Get configuration",
    description="Get current system configuration (sensitive data masked)",
    tags=["System"],
    responses={
        200: {"description": "Configuration retrieved successfully"},
        401: {"description": "Invalid API key", "model": ErrorResponse}
    }
)
async def get_config(api_key: str = Depends(verify_api_key)) -> ConfigResponse:
    """Get current configuration (without sensitive data)"""
    return ConfigResponse(
        primary_endpoint=config.primary_endpoint,
        backup_endpoint=config.backup_endpoint,
        license_key_set=bool(config.license_key),
        license_key_prefix=config.license_key[:8] + '...' if config.license_key else None,
        environment=os.getenv('ENVIRONMENT', 'development')
    )


@app.get("/health",
    summary="Simple health check",
    description="Simple health check endpoint without authentication",
    tags=["System"]
)
async def simple_health():
    """Simple health check"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
