from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

from database.connection import SessionLocal
from database.models import Event, Registration


def export_registrations_to_excel(event_id):

    db = SessionLocal()

    try:
        event = db.query(Event).filter(
            Event.id == event_id
        ).first()

        if not event:
            return None

        registrations = db.query(Registration).filter(
            Registration.event_id == event_id
        ).order_by(Registration.id.asc()).all()

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Registrations"

        headers = [
            "نام و نام خانوادگی",
            "شماره دانشجویی",
            "رشته تحصیلی",
            "شماره تماس",
            "ایمیل",
            "وضعیت ثبت‌نام",
            "تاریخ ثبت‌نام"
        ]

        sheet.append(headers)

        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(
                start_color="1F4E78",
                end_color="1F4E78",
                fill_type="solid"
            )
            cell.alignment = Alignment(horizontal="center")

        for registration in registrations:
            sheet.append([
                registration.full_name,
                registration.student_id,
                registration.major,
                registration.phone_number,
                registration.email,
                registration.status,
                registration.registered_at.strftime("%Y-%m-%d %H:%M")
                if registration.registered_at else ""
            ])

        for column in sheet.columns:
            max_length = max(
                len(str(cell.value or ""))
                for cell in column
            )
            sheet.column_dimensions[
                column[0].column_letter
            ].width = max_length + 4

        file = BytesIO()
        workbook.save(file)
        file.seek(0)

        return file

    finally:
        db.close()