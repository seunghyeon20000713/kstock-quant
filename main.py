from fastapi import FastAPI

app = FastAPI(title="K-Stock Quant API")


@app.get("/")
def health_check():
    return {"status": "ok", "message": "K-Stock Quant API is running"}