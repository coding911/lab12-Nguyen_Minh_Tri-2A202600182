# Production AI Agent

Đây là một agent AI đơn giản được thiết kế theo hướng production-ready, sử dụng FastAPI và Docker.

## Tính năng

- REST API `/ask` với authentication Bearer API key
- API `/health` để kiểm tra trạng thái
- Rate limiting đơn giản dựa trên địa chỉ IP
- Cấu hình qua biến môi trường
- Docker container ready for deployment

## Environment variables

- `AGENT_API_KEY` - required, API key cho endpoint
- `PORT` - optional, default 8000
- `RATE_LIMIT_REQUESTS` - optional, default 20
- `RATE_LIMIT_WINDOW` - optional, default 60 (seconds)

## Local run

```bash
python -m pip install -r requirements.txt
set AGENT_API_KEY=my-secret-key
python main.py
```

## Docker build

```bash
docker build -t production-ai-agent .
docker run -p 8000:8000 -e AGENT_API_KEY=my-secret-key production-ai-agent
```

## API examples

```bash
curl http://localhost:8000/health
curl http://localhost:8000/ask -X POST \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer my-secret-key" \
  -d '{"question": "What is Docker?"}'
```

## Railway deployment

1. `railway init -n production-ai-agent`
2. `railway variable set AGENT_API_KEY=my-secret-key PORT=8000 ENVIRONMENT=production`
3. `railway up`

Sau khi deploy, Railway sẽ cung cấp URL public để truy cập service.

## Live deployment

- Public URL: `https://lab12-production-agent-production.up.railway.app`
- Health check: `https://lab12-production-agent-production.up.railway.app/health`
- Ask endpoint: `https://lab12-production-agent-production.up.railway.app/ask`

> Lưu ý: API key hiện đang là `AGENT_API_KEY` trong Railway và không nên chia sẻ công khai.
