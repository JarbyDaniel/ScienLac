from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base

from db_config import database_url

engine = create_engine(database_url("gruplacdb", "GRUPLAC_DATABASE_URL", "GRUPLAC_DB"))
Session = sessionmaker(bind=engine)
session = Session()

Base = declarative_base()

