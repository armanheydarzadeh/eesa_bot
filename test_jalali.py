from handlers.admin_handler import parse_event_datetime

dates = [
    "1405/10/15 16:30",
    "2027-03-20 16:30",
    "۱۴۰۵/۱۰/۱۵ ۱۶:۳۰"
]

for date_text in dates:
    try:
        result = parse_event_datetime(date_text)
        print(f"{date_text} --> {result}")
    except ValueError as error:
        print(f"{date_text} --> ERROR: {error}")