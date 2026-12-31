from database.connection import SessionLocal
from database.models import Event


def get_all_events():

    db = SessionLocal()

    try:
        events = db.query(Event).filter(
            Event.is_active == True
        ).order_by(Event.event_date.asc()).all()

        return events

    finally:
        db.close()





def create_event(
    title,
    description,
    instructor,
    event_date,
    meeting_link,
    capacity,
    price=0
):

    db = SessionLocal()

    try:
        new_event = Event(
            title=title,
            description=description,
            instructor=instructor,
            event_date=event_date,
            meeting_link=meeting_link,
            capacity=capacity,
            price=price
        )

        db.add(new_event)
        db.commit()
        db.refresh(new_event)

        return new_event

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()





def get_event_by_id(event_id):

    db = SessionLocal()

    try:
        event = db.query(Event).filter(
            Event.id == event_id,
            Event.is_active == True
        ).first()

        return event

    finally:
        db.close()



def update_event(event_id, **kwargs):

    db = SessionLocal()

    try:
        event = db.query(Event).filter(
            Event.id == event_id
        ).first()

        if not event:
            return None

        for key, value in kwargs.items():
            if hasattr(event, key):
                setattr(event, key, value)

        db.commit()
        db.refresh(event)

        return event

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def deactivate_event(event_id):

    db = SessionLocal()

    try:
        event = db.query(Event).filter(
            Event.id == event_id
        ).first()

        if not event:
            return False

        event.is_active = False

        db.commit()

        return True

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def get_event_by_id(event_id):
    db = SessionLocal()

    try:
        event = db.query(Event).filter(
            Event.id == event_id,
            Event.is_active == True
        ).first()

        return event

    finally:
        db.close()


def reactivate_event(event_id):

    db = SessionLocal()

    try:
        event = db.query(Event).filter(
            Event.id == event_id
        ).first()

        if not event:
            return False

        event.is_active = True

        db.commit()

        return True

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()




def get_inactive_events():

    db = SessionLocal()

    try:
        events = db.query(Event).filter(
            Event.is_active == False
        ).order_by(
            Event.event_date.asc()
        ).all()

        return events

    finally:
        db.close()