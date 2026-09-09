import logging
import time
from datetime import date, datetime, timedelta

import httpx
import requests

from config import get_universe_size
from financial_client import get_profitability_indicators
from market_client import get_latest_market_snapshots
from metric_collection_errors import DataUnavailableError
from metric_sync_run_repository import (
    publish_successful_metric_sync,
    record_failed_metric_sync_run,
)
from notification_service import create_ranking_change_notifications
from quant_scoring import calculate_rankings
from universe_service import get_kospi_universe_candidates
from valuation_client import get_annual_valuation_inputs


BUSINESS_YEAR = "2025"
MOMENTUM_LOOKBACK_DAYS = 180
METRIC_REQUEST_INTERVAL_SECONDS = 0.25
METRIC_COLLECTION_MAX_ATTEMPTS = 3
logger = logging.getLogger(__name__)

DATE_CHECK_STOCK_CODES = [
    "005930",
    "000660",
    "005380",
]


def get_roe(corp_code: str) -> tuple[date, float]:
    indicators = get_profitability_indicators(
        corp_code,
        BUSINESS_YEAR,
    )

    roe_item = next(
        (
            item
            for item in indicators
            if item.get("idx_nm") == "ROE"
            and item.get("idx_val")
        ),
        None,
    )

    if roe_item is None:
        raise DataUnavailableError("OpenDART 응답에서 ROE를 찾지 못했습니다.")

    return (
        date.fromisoformat(roe_item["stlm_dt"]),
        float(roe_item["idx_val"]),
    )


def calculate_momentum(
    current_price: float,
    past_price: float,
) -> float:
    return round((current_price / past_price - 1) * 100, 3)


def collect_stock_metric(
    stock_info: dict,
    current_snapshot: dict,
    past_snapshot: dict,
) -> dict:
    _, roe = get_roe(stock_info["corp_code"])
    valuation = get_annual_valuation_inputs(
        stock_info["corp_code"],
        BUSINESS_YEAR,
    )

    current_price = current_snapshot["closing_price"]
    past_price = past_snapshot["closing_price"]
    listed_shares = current_snapshot["listed_shares"]

    eps = valuation["eps"]
    total_equity = valuation["total_equity"]
    bps = total_equity / listed_shares

    per = round(current_price / eps, 3) if eps > 0 else None
    pbr = round(current_price / bps, 3) if bps > 0 else None
    momentum_score = calculate_momentum(
        current_price,
        past_price,
    )

    return {
        "stock_code": stock_info["stock_code"],
        "roe": roe,
        "eps": eps,
        "per": per,
        "pbr": pbr,
        "momentum_score": momentum_score,
        "total_score": None,
    }


def collect_stock_metric_with_retry(
    stock_info: dict,
    current_snapshot: dict,
    past_snapshot: dict,
) -> dict:
    last_error: Exception | None = None

    for attempt in range(1, METRIC_COLLECTION_MAX_ATTEMPTS + 1):
        try:
            return collect_stock_metric(stock_info, current_snapshot, past_snapshot)
        except DataUnavailableError:
            raise
        except (requests.RequestException, httpx.HTTPError, ValueError) as error:
            last_error = error
            if attempt == METRIC_COLLECTION_MAX_ATTEMPTS:
                break
            delay = METRIC_REQUEST_INTERVAL_SECONDS * attempt
            print(
                f"{stock_info['stock_code']} 수집 재시도 "
                f"({attempt}/{METRIC_COLLECTION_MAX_ATTEMPTS - 1}) - {delay:.2f}초 대기"
            )
            time.sleep(delay)
        except Exception:
            # OpenDART business responses other than transport, HTTP, or
            # parsing failures are not retried.  In particular, callers can
            # distinguish a no-data response via DataUnavailableError.
            raise

    raise RuntimeError(
        f"{stock_info['stock_code']} 수집 최종 실패: {last_error}"
    ) from last_error


def main():
    started_at = datetime.now()
    current_date = None
    universe: list[dict] = []
    metrics: list[dict] = []

    current_market_date, _ = get_latest_market_snapshots(
        DATE_CHECK_STOCK_CODES,
    )
    current_date = date.fromisoformat(
        f"{current_market_date[:4]}-"
        f"{current_market_date[4:6]}-"
        f"{current_market_date[6:]}"
    )

    universe_size = get_universe_size()
    candidates = get_kospi_universe_candidates(current_market_date)
    # Use every eligible market-cap candidate.  Data-unavailable companies are
    # intentionally skipped, so a fixed-size pre-slice could otherwise prevent
    # a 100-stock run from finding enough replacements.
    candidate_pool = candidates
    if len(candidate_pool) < universe_size:
        error_summary = (
            f"KOSPI 유니버스가 목표 {universe_size}개 미만입니다: "
            f"{len(candidate_pool)}개"
        )
        print(error_summary)
        record_failed_metric_sync_run(
            started_at=started_at,
            finished_at=datetime.now(),
            krx_market_date=current_date,
            target_count=universe_size,
            success_count=0,
            error_summary=error_summary,
        )
        raise RuntimeError(error_summary)
    stock_codes = [stock["stock_code"] for stock in candidate_pool]

    _, current_snapshots = get_latest_market_snapshots(
        stock_codes,
        start_date=current_date,
        require_all=False,
    )
    past_market_date, past_snapshots = get_latest_market_snapshots(
        stock_codes,
        start_date=current_date - timedelta(days=MOMENTUM_LOOKBACK_DAYS),
        require_all=False,
    )

    print(f"현재 종가 기준일: {current_market_date}")
    print(f"모멘텀 비교 기준일: {past_market_date}")
    print(
        f"분석 목표 종목 수: {universe_size}, "
        f"재무 검증 후보 수: {len(candidate_pool)}"
    )

    transient_failures: list[str] = []
    data_unavailable: list[str] = []

    for index, stock_info in enumerate(candidate_pool):
        stock_code = stock_info["stock_code"]

        try:
            if stock_code not in current_snapshots:
                raise DataUnavailableError("현재 KRX 종가 또는 상장주식수가 없습니다.")
            if stock_code not in past_snapshots:
                raise DataUnavailableError(
                    f"모멘텀 기준일 {past_market_date}의 KRX 종가가 없습니다."
                )
            metric = collect_stock_metric_with_retry(
                stock_info,
                current_snapshots[stock_code],
                past_snapshots[stock_code],
            )
            metric["measured_at"] = current_date
            metrics.append(metric)
            universe.append(stock_info)
            if len(metrics) == universe_size:
                break
        except DataUnavailableError as error:
            data_unavailable.append(
                f"{stock_code}({stock_info['company']}): {error}"
            )
            print(f"데이터 미충족 제외: {data_unavailable[-1]}")
        except Exception as error:
            transient_failures.append(f"{stock_code}({stock_info['company']}): {error}")
            break
        finally:
            if index < len(candidate_pool) - 1:
                time.sleep(METRIC_REQUEST_INTERVAL_SECONDS)

    if transient_failures or len(metrics) != universe_size:
        error_summary = "; ".join(transient_failures)
        if len(metrics) != universe_size and not transient_failures:
            error_summary = "데이터 미충족 제외 후 목표 유니버스를 채우지 못했습니다."
        print(
            f"지표 수집 실패: 목표={universe_size}, 성공={len(metrics)}, "
            f"데이터 미충족 제외={len(data_unavailable)}, "
            f"일시 실패={len(transient_failures)}; {error_summary}"
        )
        record_failed_metric_sync_run(
            started_at=started_at,
            finished_at=datetime.now(),
            krx_market_date=current_date,
            target_count=universe_size,
            success_count=len(metrics),
            error_summary=error_summary,
            data_unavailable_count=len(data_unavailable),
            transient_failure_count=len(transient_failures),
        )
        raise RuntimeError(
            f"목표 {universe_size}개 중 성공 {len(metrics)}개 수집 실패"
        )

    rankings = calculate_rankings(
        [
            {
                "company": stock["company"],
                "stock_code": metric["stock_code"],
                "roe": metric["roe"],
                "per": metric["per"],
                "pbr": metric["pbr"],
                "momentum_score": metric["momentum_score"],
            }
            for stock, metric in zip(universe, metrics, strict=True)
        ]
    )

    try:
        run_id = publish_successful_metric_sync(
            started_at=started_at,
            finished_at=datetime.now(),
            krx_market_date=current_date,
            universe=universe,
            metrics=metrics,
            rankings=rankings,
            data_unavailable_count=len(data_unavailable),
        )
    except Exception as error:
        error_summary = f"발행 트랜잭션 실패: {error}"
        print(error_summary)
        record_failed_metric_sync_run(
            started_at=started_at,
            finished_at=datetime.now(),
            krx_market_date=current_date,
            target_count=universe_size,
            success_count=len(metrics),
            error_summary=error_summary,
            data_unavailable_count=len(data_unavailable),
        )
        raise

    try:
        notification_count = create_ranking_change_notifications(run_id)
        print(f"관심 종목 변화 알림 {notification_count}건 생성 완료")
    except Exception:
        # Ranking publication is already committed. Alerts are best-effort and
        # must never turn a successful ranking run into a failed one.
        logger.exception("관심 종목 변화 알림 생성 실패")

    print(
        f"{current_market_date} 기준 "
        f"랭킹 스냅샷 저장 완료 (run_id={run_id}, "
        f"목표={universe_size}, 성공={len(metrics)}, 데이터 미충족 제외={len(data_unavailable)}, 일시 실패=0)"
    )


if __name__ == "__main__":
    main()
