# eesa_bot
EESA Bot

A Telegram bot developed for the Electrical Engineering Scientific Association (EESA) at the University of Isfahan.

EESA Bot provides an integrated platform for managing academic events, handling registrations, processing payment receipts, and communicating with students.

Features

- Event Management: Create, edit, activate, and deactivate academic events.
- Event Registration: Collect and manage student registration information.
- Payment Management: Accept payment receipts and allow administrators to review, approve, or reject payments.
- Announcements: Publish and manage association announcements.
- Automated Reminders: Send event reminders to registered participants.
- Registration Status: Allow users to check their registration status.
- Feedback System: Collect feedback and suggestions from students.
- Admin Panel: Provide administrative tools for managing events, registrations, payments, and announcements.
- Multi-Admin Support: Support multiple authorized administrators.

Tech Stack

- Python
- pyTelegramBotAPI
- PostgreSQL
- SQLAlchemy
- Alembic
- Docker
- APScheduler

Project Structure

eesa_bot/
├── database/
├── handlers/
├── services/
├── migrations/
├── main.py
├── requirements.txt
├── alembic.ini
├── .gitignore
└── README.md

Installation

1. Clone the repository

git clone <REPOSITORY_URL>
cd eesa_bot

2. Create a virtual environment

python -m venv venv

Activate it:

Windows:

venv\Scripts\activate

3. Install dependencies

pip install -r requirements.txt

4. Configure environment variables

Create a ".env" file in the project root and configure the required environment variables.

Make sure to keep your bot token, database credentials, and other sensitive information private.

5. Run database migrations

alembic upgrade head

6. Run the bot

python main.py

Security

- Sensitive credentials are stored in environment variables.
- The ".env" file is excluded from version control.
- Administrative operations are restricted to authorized users.

Purpose

This project was developed to improve the management of academic activities and provide students with easier access to events and services offered by the Electrical Engineering Scientific Association.

---

Developed for the Electrical Engineering Scientific Association (EESA), University of Isfahan.

