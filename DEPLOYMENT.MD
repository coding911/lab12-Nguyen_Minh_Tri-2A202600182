# Deployment Information

## Public URL
https://lab12-production-agent-production.up.railway.app

## Platform
Railway

## Test Commands

### Health Check
```bash
curl https://lab12-production-agent-production.up.railway.app/health
# Expected: {"status": "ok", "environment": "production"}
```

### Ask Endpoint
```bash
curl https://lab12-production-agent-production.up.railway.app/ask \
  -X POST \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer NcqMQ0tUQFHs6PPKI91cet7PJ0cuUBmx" \
  -d '{"question": "What is Railway?"}'
# Expected: JSON response with answer, model, request_id
```

## Notes
- API key is required for `/ask` requests via `Authorization: Bearer <API_KEY>`.
- The service is deployed with Docker on Railway using the `my-production-agent` project.
- If you need to rotate the API key, update `AGENT_API_KEY` in Railway environment variables.
