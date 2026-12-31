from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Numeric,
    func
)

from database.models import Base


class Payment(Base):

    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)

    registration_id = Column(
        Integer,
        ForeignKey("registrations.id"),
        nullable=False
    )

    amount = Column(
        Numeric(12, 0),
        nullable=False
    )

    tracking_code = Column(
        String(100),
        nullable=True
    )

    receipt_file_id = Column(
        String(300),
        nullable=True
    )

    status = Column(
        String(30),
        nullable=False,
        default="pending",
        server_default="pending"
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )