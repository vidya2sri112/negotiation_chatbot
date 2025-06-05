from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase

# Define base class for SQLAlchemy models (optional but useful for type hinting and clarity)
class Base(DeclarativeBase):
    pass

# Create SQLAlchemy db instance with custom model base
db = SQLAlchemy(model_class=Base)
