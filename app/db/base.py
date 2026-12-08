from sqlalchemy.orm import DeclarativeBase

# Every SQLAlchemy table model will inherit from Base, and keeping it in its own
# file prevents circular imports.
class Base(DeclarativeBase):
    pass