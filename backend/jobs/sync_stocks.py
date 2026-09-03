from dart_client import get_listed_stocks
from stock_repository import save_stocks


def main():
    stocks = get_listed_stocks()
    saved_count = save_stocks(stocks)

    print(f"OpenDART 상장 종목 {len(stocks)}개 확인")
    print(f"새로 저장한 종목 {saved_count}개")


if __name__ == "__main__":
    main()