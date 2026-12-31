from services.payment_service import create_payment

try:
    result = create_payment(registration_id=6)

    if result == "registration_not_found":
        print("Registration not found")

    elif result == "event_not_found":
        print("Event not found")

    elif result == "pending_payment_exists":
        print("A pending payment already exists")

    else:
        print("Payment created successfully")
        print("Payment ID:", result.id)
        print("Amount:", result.amount)
        print("Status:", result.status)

except Exception as e:
    print("Error:", e)