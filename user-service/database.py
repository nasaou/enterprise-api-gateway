from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, declarative_base
import os

DATABSE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://user:password@postgres:5432/user_service_db"
)

engine = create_engine(DATABSE_URL)

# Creates a session to interact with the db
# no auto-commits unless it's forced by the method commit()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Provides a foundation that allows to define
#  your databse schema as elegant python classes
Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    email = Column(String, unique=True, index=True)


def create_db_table():
    # uses the database's meatadata declared in the use's class
    # that inherits from the base class, binds everythings and creates all the tables
    Base.metadata.create_all(bind=engine)
