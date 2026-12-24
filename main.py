import json
import logging
import os
import time
from functools import lru_cache
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from azure.identity import ManagedIdentityCredential
from azure.storage.blob import BlobServiceClient
from azure.keyvault.secrets import SecretClient

logging.basicConfig(level=logging.INFO, format="%(message)s")
logging.getLogger("azure").setLevel(logging.WARNING)
logger = logging.getLogger("mlops-api")

app = FastAPI(title="MLOps FastAPI on Azure", version="0.3.0")

STORAGE_URL = os.getenv("STORAGE_ACCOUNT_URL")
KEY_VAULT_URL = os.getenv("KEY_VAULT_URL")
AZURE_CLIENT_ID = os.getenv("AZURE_CLIENT_ID")


class PredictRequest(BaseModel):
    features: list[float]


def log_event(event: str, **kwargs):
    payload = {"event": event, "env": os.getenv("APP_ENV", "local"), **kwargs}
    logger.info(json.dumps(payload))


@lru_cache(maxsize=1)
def get_credential():
    return ManagedIdentityCredential(client_id=AZURE_CLIENT_ID)


@lru_cache(maxsize=1)
def get_expected_api_key() -> str | None:
    if not KEY_VAULT_URL:
        return None
    client = SecretClient(vault_url=KEY_VAULT_URL, credential=get_credential())
    return client.get_secret("app-api-key").value


def load_model_config() -> dict:
    if not STORAGE_URL:
        return {"model_version": "local-fallback", "multiplier": 1.0}
    client = BlobServiceClient(account_url=STORAGE_URL, credential=get_credential())
    blob = client.get_blob_client(container="artifacts", blob="model_config.json")
    return json.loads(blob.download_blob().readall())


@app.get("/health")
def health():
    return {"status": "ok", "env": os.getenv("APP_ENV", "local")}


@app.post("/predict")
def predict(payload: PredictRequest, x_api_key: str | None = Header(default=None)):
    start = time.perf_counter()
    expected_key = get_expected_api_key()
    if expected_key and x_api_key != expected_key:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        log_event("predict_unauthorized", status=401, latency_ms=latency_ms)
        raise HTTPException(status_code=401, detail="Invalid or missing API key")

    cfg = load_model_config()
    base_score = sum(payload.features) / max(len(payload.features), 1)
    score = round(base_score * cfg["multiplier"], 4)
    latency_ms = round((time.perf_counter() - start) * 1000, 2)

    log_event(
        "predict_success",
        status=200,
        model_version=cfg["model_version"],
        n_features=len(payload.features),
        score=score,
        latency_ms=latency_ms,
    )
    return {
        "score": score,
        "model_version": cfg["model_version"],
        "n_features": len(payload.features),
    }
