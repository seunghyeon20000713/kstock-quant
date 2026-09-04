from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from dart_client import get_recent_disclosures
from disclosure_repository import get_saved_disclosures, save_disclosures
from ranking_service import get_latest_rankings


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
    disclosures = [
        {
            "company": item.get("corp_name"),
            "stock_code": item.get("stock_code"),
            "report_name": item.get("report_nm"),
            "received_at": item.get("rcept_dt"),
        }
        for item in data.get("list", [])
    ]

    saved_count = save_disclosures(disclosures)

    return {
        "status": data.get("status"),
        "total_count": len(disclosures),
        "saved_count": saved_count,
        "disclosures": disclosures,
    }


@app.get("/api/v1/disclosures/stored")
def stored_disclosures():
    disclosures = get_saved_disclosures()

    return {
        "total_count": len(disclosures),
        "disclosures": disclosures,
    }


@app.get("/api/v1/rankings")
def rankings():
    ranking_data = get_latest_rankings()

    return {
        "total_count": len(ranking_data),
        "rankings": ranking_data,
    }