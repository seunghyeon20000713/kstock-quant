from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from dart_client import get_recent_disclosures
from disclosure_repository import get_saved_disclosures, save_disclosures
from ranking_service import get_latest_rankings, get_ranking_detail
from ranking_snapshot_repository import get_ranking_history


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


@app.get("/api/v1/rankings/{stock_code}/history")
def ranking_history(stock_code: str):
    history = get_ranking_history(stock_code)

    return {
        "stock_code": stock_code,
        "history_count": len(history),
        "history": history,
    }


@app.get("/api/v1/rankings/{stock_code}")
def ranking_detail(stock_code: str):
    ranking = get_ranking_detail(stock_code)

    if ranking is None:
        return {
            "detail": "해당 종목의 최신 랭킹 데이터가 없습니다."
        }

    return ranking