import redis
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, scoped_session, sessionmaker
from app.config import DATABASE_URL, REDIS_URL

if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        connect_args={"timeout": 30},
    )
else:
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_recycle=300,
    )

S = scoped_session(sessionmaker(bind=engine))
R = redis.from_url(REDIS_URL, decode_responses=True)
Base = declarative_base()
