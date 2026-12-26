import redis
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, scoped_session, sessionmaker
from app.config import DATABASE_URL as URL, REDIS_URL

engine = create_engine(URL, pool_pre_ping=True,
                       connect_args={"timeout": 30} if URL.startswith("sqlite") else {})
S = scoped_session(sessionmaker(bind=engine))
R = redis.from_url(REDIS_URL, decode_responses=True)
Base = declarative_base()
