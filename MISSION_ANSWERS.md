# Day 12 Lab - Mission Answers

## Part 1: Localhost vs Production

### Exercise 1.1: Anti-patterns found
1. hardcode API key
2. don't have config management
3. use print() for logging
4. print API key
5. don't have /health & /ready endpoint
6. hardcode port, domain

### Exercise 1.3: Comparison table
| Feature | Develop | Production | Why Important? |
|---------|---------|------------|----------------|
| Config | Hardcode | Env vars | avoid key to be leaked |
| Health check | no | yes | know whether system works normally or not |
| Logging | print() | JSON | structured log is easier to read and fix |
| Shutdown | Suddenly | Graceful | know why it shutdowns and guarantee user's experience |

## Part 2: Docker

### Exercise 2.1: Dockerfile questions
1. Base image: python:3.11
2. Working directory: /app
3. Because docker doesn't know about system's files until copying them into image
4. CMD supplies default command when container runs and can be overwrote. ENTRYPOINT supplies mandatory command when container runs and not easy to be overwrote like CMD

### Exercise 2.3: Image size comparison
- Develop: 1.66 GB
- Production: 236 MB
- Difference: 86.14 %

## Part 3: Cloud Deployment

### Exercise 3.1: Railway deployment
- URL: https://lab123-production.up.railway.app
- Screenshot: https://github.com/coding911/lab12-Nguyen_Minh_Tri-2A202600182/blob/master/screenshot.png

## Part 4: API Security

### Exercise 4.1-4.3: Test results
| Command | Result |
| --- | --- |
| curl "http://localhost:8000/ask?question=Hello" -X POST | {"detail":"Missing API key. Include header: X-API-Key: <your-key>"} |
| curl "http://localhost:8000/ask?question=Hello" -X POST -H "X-API-Key: secret-key-123" | {"detail":"Invalid API key."} |
| curl "http://localhost:8000/ask?question=Hello" -X POST -H "X-API-Key: demo-key-change-in-production" | {"question":"Hello","answer":"Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận."} |
| curl -X POST http://localhost:8000/auth/token -H "Content-Type: application/json" -d "{\"username\":\"student\",\"password\":\"demo123\"}" | {"access_token":"eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJzdHVkZW50Iiwicm9sZSI6InVzZXIiLCJpYXQiOjE3NzY0MzQzOTMsImV4cCI6MTc3NjQzNzk5M30.9tcvahatP5hGxmqGsqob5_YpUaBXA_dOj324IkFwIH4","token_type":"bearer","expires_in_minutes":60,"hint":"Include in header: Authorization: Bearer eyJ0eXAiOiJKV1QiLCJh..."} |
| curl http://localhost:8000/ask -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{"question": "Explain JWT"}' | {"question":"Explain JWT","answer":"Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đi nhé.","usage":{"requests_remaining":9,"budget_remaining_usd":3.2e-05}} |
| for i in {1..20}; do curl http://localhost:8000/ask -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{"question": "Test '$i'"}' echo "" done | {"detail":{"error":"Rate limit exceeded","limit":10,"window_seconds":60,"retry_after_seconds":56}} |

### Exercise 4.4: Cost guard implementation
I would use Redis to track each user’s monthly spending with a unique key formatted as `budget:{user_id}:{YYYY-MM}`, which naturally separates data by month and avoids manual resets. When the function is called, I retrieve the current spending (defaulting to 0 if not found) and check whether adding the estimated cost would exceed the $10 monthly limit. If it does, I return False; otherwise, I update the spending in Redis and return True. To ensure correctness under concurrent requests, I would use atomic operations like `INCRBYFLOAT` or Redis transactions.

## Part 5: Scaling & Reliability

### Exercise 5.1-5.5: Implementation notes
```
@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/ready")
def ready():
    try:
        r.ping()
        db.execute("SELECT 1")
        return {"status": "ready"}
    except:
        return JSONResponse(
            status_code=503,
            content={"status": "not ready"}
        )
```
The `/health` endpoint is a simple liveness check that returns a static response to indicate the service is running. The `/ready` endpoint is a readiness check that verifies whether the application is able to serve requests by ensuring its dependencies are available. It attempts to ping Redis and execute a simple query (`SELECT 1`) against the database to confirm connectivity. If both checks succeed, it returns a "ready" status; otherwise, it catches any exception and responds with a 503 status code, indicating the service is not ready to handle requests.

```
import signal
import sys
import threading
import time

is_shutting_down = False
active_requests = 0
lock = threading.Lock()

def shutdown_handler(signum, frame):
    """Handle SIGTERM from container orchestrator"""
    global is_shutting_down

    print("Received SIGTERM. Starting graceful shutdown...")
    is_shutting_down = True

    # (app should check is_shutting_down before processing new requests)

    timeout = 10  # seconds
    start_time = time.time()

    while True:
        with lock:
            if active_requests == 0:
                break

        if time.time() - start_time > timeout:
            print("Timeout reached, forcing shutdown...")
            break

        time.sleep(0.5)

    try:
        r.close()      # Redis
    except:
        pass

    try:
        db.close()     # Database
    except:
        pass

    print("Shutdown complete.")
    
    sys.exit(0)

signal.signal(signal.SIGTERM, shutdown_handler)
```
The shutdown handler implements a graceful shutdown mechanism triggered by a SIGTERM signal. When invoked, it sets a global flag to stop accepting new requests and waits for any ongoing requests to complete within a configurable timeout. It then safely closes external resources such as Redis and database connections. Finally, the process exits cleanly. This approach helps prevent data loss and ensures in-flight requests are handled properly before termination.
> curl -X POST "http://localhost:8000/ask?question=Long%20task" &   
> kill -TERM $PID  

Still get the response: {"answer":"Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận."} 