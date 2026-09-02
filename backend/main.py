from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from dart_client import get_recent_disclosures


app = FastAPI(title="K-Stock Quant API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def health_check():
    return {
        "status": "ok",
        "message": "K-Stock Quant API is running",
    }


@app.get("/api/v1/disclosures")
def recent_disclosures():
    data = get_recent_disclosures()

    disclosures = []

    for item in data.get("list", []):
        disclosures.append(
            {
                "company": item.get("corp_name"),
                "stock_code": item.get("stock_code"),
                "report_name": item.get("report_nm"),
                "received_at": item.get("rcept_dt"),
            }
        )

    return {
        "status": data.get("status"),
        "total_count": len(disclosures),
        "disclosures": disclosures,
    }