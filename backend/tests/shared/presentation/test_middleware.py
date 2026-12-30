from fastapi import FastAPI
from fastapi.testclient import TestClient

from shared.presentation.http.middleware import REQUEST_ID_HEADER, RequestIDMiddleware

app = FastAPI()
app.add_middleware(RequestIDMiddleware)


@app.get("/ping")
async def ping() -> dict[str, str]:
    return {"ok": "yes"}


client = TestClient(app)


def test_echoes_inbound_request_id():
    response = client.get("/ping", headers={REQUEST_ID_HEADER: "abc123"})

    assert response.status_code == 200
    assert response.headers[REQUEST_ID_HEADER] == "abc123"


def test_mints_a_request_id_when_missing():
    response = client.get("/ping")

    assert len(response.headers[REQUEST_ID_HEADER]) == 32
