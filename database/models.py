from sqlalchemy import (
    Column,
    Integer,
    BigInteger,
    String,
    Text,
    DateTime,
    Boolean ,
    func ,
    Numeric
)

from sqlalchemy.orm import declarative_base
from sqlalchemy import ForeignKey , UniqueConstraint

Base = declarative_base()


class Event(Base):

    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String(200), nullable=False)

    description = Column(Text)

    instructor = Column(String(150))

    event_date = Column(DateTime(timezone=True), nullable=False)

    meeting_link = Column(String(500))

    capacity = Column(Integer)

    is_active = Column(Boolean, default=True)
    price = Column(
    Numeric(12, 0),
    nullable=False,
    default=0,
    server_default="0"
)



class User(Base):

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    telegram_id = Column(BigInteger, unique=True, nullable=False)

    first_name = Column(String(100), nullable=False)

    last_name = Column(String(100), nullable=True)

    username = Column(String(100), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )






class Registration(Base):

    __tablename__ = "registrations"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    event_id = Column(
        Integer,
        ForeignKey("events.id"),
        nullable=False
    )
    full_name = Column(String(150), nullable=False)

    student_id = Column(String(30), nullable=False)

    major = Column(String(100), nullable=False)

    phone_number = Column(String(20), nullable=False)

    email = Column(String(150), nullable=True)
    status = Column(
    String(30),
    nullable=False,
    default="pending_payment",
    server_default="pending_payment"
)

    registered_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "event_id",
            name="uq_user_event"
        ),
    )



class Announcement(Base):

    __tablename__ = "announcements"

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String(200), nullable=False)

    content = Column(Text, nullable=False)

    photo_file_id = Column(String(300), nullable=True)

    event_id = Column(
        Integer,
        ForeignKey("events.id"),
        nullable=True
    )

    is_active = Column(Boolean, default=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )



class ReminderLog(Base):

    __tablename__ = "reminder_logs"

    id = Column(Integer, primary_key=True, index=True)

    registration_id = Column(
        Integer,
        ForeignKey("registrations.id"),
        nullable=False
    )

    reminder_type = Column(
        String(20),
        nullable=False
    )

    sent_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint(
            "registration_id",
            "reminder_type",
            name="uq_registration_reminder"
        ),
    )



class Feedback(Base):

    __tablename__ = "feedbacks"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    message = Column(Text, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )