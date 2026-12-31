from services.reminder_service import reminder_already_sent

class FakeQuery:

    def __init__(self, result):
        self.result = result

    def filter(self, *args, **kwargs):
        return self

    def first(self):
        return self.result


class FakeSession:

    def __init__(self, result):
        self.result = result

    def query(self, *args):
        return FakeQuery(self.result)


# حالت اول: یادآوری قبلاً ثبت شده است
session1 = FakeSession(result=object())

result1 = reminder_already_sent(
    session1,
    registration_id=1,
    reminder_type="24_hours"
)

print("Already sent:", result1)


# حالت دوم: یادآوری هنوز ثبت نشده است
session2 = FakeSession(result=None)

result2 = reminder_already_sent(
    session2,
    registration_id=2,
    reminder_type="1_hour"
)

print("Not sent yet:", result2)
