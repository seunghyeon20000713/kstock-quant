from database import engine
from models import Base

Base.metadata.create_all(bind=engine)

print("데이터베이스 표 생성 완료")