from fastapi import FastAPI

app = FastAPI(title="Conference API")


@app.get("/health")
def health():
    """Проверка, что приложение живо."""
    return {"status": "ok"}
