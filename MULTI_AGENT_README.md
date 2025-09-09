# Multi-Agent Backend System

This document describes the Multi-Agent Backend System built on top of the FastAPI application. The system allows clients to submit requirements and automatically routes them to appropriate AI agents for processing.

## Architecture Overview

The Multi-Agent System consists of several key components:

### 1. Agents Module (`app/ai_agents/`)
- **`base_agent.py`** - Base class with shared logic for all agents
- **`employee_agent.py`** - Handles employee-related tasks
- **`hr_agent.py`** - Handles HR policy and compliance queries
- **`router.py`** - Routes requirements to appropriate agents

### 2. Database Models
- **`Requirement`** - Stores client requirements
- **`Agent`** - Stores agent configurations and capabilities
- **`Response`** - Stores agent responses to requirements

### 3. API Endpoints
- **`/api/v1/requirements/`** - Requirement management
- **`/api/v1/agents/`** - Agent management

## Features

### Agent Capabilities

#### Employee Agent
- Attendance management
- Leave requests and time off
- Payroll calculations
- Employee profiles
- Schedule management
- Performance tracking
- Benefits information
- Policy queries

#### HR Agent
- Policy management
- Compliance monitoring
- Recruitment support
- Training coordination
- Employee relations
- Performance management
- Benefits administration
- Workplace safety
- Legal compliance
- Organizational development

### API Endpoints

#### Requirements
- `POST /api/v1/requirements/submit` - Submit a requirement
- `POST /api/v1/requirements/submit-with-file` - Submit with file attachment
- `GET /api/v1/requirements/{id}/status` - Get requirement status
- `GET /api/v1/requirements/` - List requirements
- `PUT /api/v1/requirements/{id}` - Update requirement
- `DELETE /api/v1/requirements/{id}` - Delete requirement
- `GET /api/v1/requirements/{id}/responses` - Get responses
- `POST /api/v1/requirements/batch` - Submit multiple requirements
- `GET /api/v1/requirements/stats/overview` - Get statistics
- `POST /api/v1/requirements/search` - Search requirements

#### Agents
- `GET /api/v1/agents/list` - List available agents
- `GET /api/v1/agents/{id}` - Get agent details
- `POST /api/v1/agents/` - Create new agent (admin only)
- `PUT /api/v1/agents/{id}` - Update agent (admin only)
- `DELETE /api/v1/agents/{id}` - Delete agent (admin only)
- `POST /api/v1/agents/{id}/run` - Manually trigger agent
- `GET /api/v1/agents/{id}/status` - Get agent status
- `GET /api/v1/agents/stats/overview` - Get agent statistics
- `GET /api/v1/agents/performance` - Get performance metrics
- `POST /api/v1/agents/search` - Search agents

## Usage Examples

### 1. Submit a Requirement

```bash
curl -X POST "http://localhost:8000/api/v1/requirements/submit" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "content": "I need to request 5 days of vacation leave",
    "priority": 2
  }'
```

### 2. Submit with File

```bash
curl -X POST "http://localhost:8000/api/v1/requirements/submit-with-file" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "content=I need help with my payroll calculation" \
  -F "priority=2" \
  -F "file=@payroll_document.pdf"
```

### 3. Check Requirement Status

```bash
curl -X GET "http://localhost:8000/api/v1/requirements/{requirement_id}/status" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 4. List Available Agents

```bash
curl -X GET "http://localhost:8000/api/v1/agents/list" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 5. Manually Trigger Agent

```bash
curl -X POST "http://localhost:8000/api/v1/agents/{agent_id}/run" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "requirement_id": "requirement-uuid",
    "config": {}
  }'
```

## Agent Workflow

1. **Requirement Submission**: Client submits requirement via API
2. **Agent Routing**: System automatically routes to appropriate agent
3. **Agent Processing**: Agent processes requirement using its workflows
4. **Response Generation**: Agent generates structured response
5. **Database Storage**: Response stored in database
6. **Client Retrieval**: Client can fetch response via API

## Adding New Agents

To add a new agent:

1. Create agent class in `app/ai_agents/`:
```python
from app.ai_agents.base_agent import BaseAgent

class MyAgent(BaseAgent):
    def get_capabilities(self):
        return ["capability1", "capability2"]
    
    def get_tools(self):
        return ["tool1", "tool2"]
    
    def get_workflows(self):
        return ["workflow1", "workflow2"]
    
    async def process_requirement(self, requirement, context):
        # Implement processing logic
        return {"text": "Response text", "confidence_score": 95}
```

2. Register agent in `app/ai_agents/router.py`:
```python
self.agents["my_agent"] = MyAgent
```

3. Create agent record in database:
```python
from app.scripts.init_agents import init_agents
await init_agents()
```

## Configuration

### Environment Variables

Add these to your `.env` file:

```env
# AI Agent Configuration
OPENAI_API_KEY=your_openai_api_key
ANTHROPIC_API_KEY=your_anthropic_api_key

# Agent Router Configuration
AGENT_ROUTER_ENABLED=true
AGENT_MAX_CONCURRENT_TASKS=10
AGENT_TIMEOUT_SECONDS=300
```

### Agent Configuration

Each agent can be configured with custom settings:

```python
agent_config = {
    "attendance_system": {"enabled": True},
    "leave_system": {"enabled": True},
    "payroll_system": {"enabled": True},
    "custom_setting": "value"
}
```

## Monitoring and Logging

### Agent Performance Metrics
- Total tasks processed
- Success/failure rates
- Average processing time
- Current utilization
- Last active time

### Logging
All agent activities are logged with structured logging:
- Agent execution start/end
- Requirement processing
- Error handling
- Performance metrics

### Health Checks
- Agent availability
- Database connectivity
- Redis connectivity
- Agent router status

## Error Handling

The system includes comprehensive error handling:

1. **Agent Errors**: Captured and logged
2. **Requirement Failures**: Marked as failed with error message
3. **Retry Logic**: Automatic retry for transient failures
4. **Fallback**: Graceful degradation when agents unavailable

## Security

- JWT authentication required for all endpoints
- Role-based access control (admin vs client)
- Input validation and sanitization
- File upload security
- Rate limiting

## Scalability

The system is designed for horizontal scaling:

- Stateless agent instances
- Database-backed persistence
- Redis for caching and task queues
- Celery for background processing
- Docker containerization

## Development

### Running the System

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Initialize database:
```bash
python -m app.scripts.init_agents
```

3. Start the application:
```bash
uvicorn app.main:app --reload
```

4. Start Celery worker (optional):
```bash
celery -A app.workers.tasks worker --loglevel=info
```

### Testing

Run tests with:
```bash
pytest tests/
```

### API Documentation

Access interactive API documentation at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Troubleshooting

### Common Issues

1. **Agent not responding**: Check agent status and logs
2. **Requirement stuck in processing**: Check agent availability
3. **Database errors**: Verify database connection
4. **File upload issues**: Check file permissions and size limits

### Debug Mode

Enable debug logging:
```python
import logging
logging.getLogger("app.ai_agents").setLevel(logging.DEBUG)
```

## Future Enhancements

- Vector database integration for semantic search
- Advanced agent orchestration
- Real-time agent communication
- Machine learning-based agent selection
- Advanced analytics and reporting
- Multi-language support
- Agent marketplace
