from flask import Flask
import os

app = Flask(__name__)


@app.route("/")
def home():
    return "EESA Bot is running!", 200


@app.route("/health")
def health():
    return {
        "status": "healthy",
        "service": "EESA Bot"
    }, 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))

    app.run(
        host="0.0.0.0",
        port=port
    )