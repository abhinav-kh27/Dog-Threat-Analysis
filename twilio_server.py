import os
import requests
from dotenv import load_dotenv
from twilio.rest import Client
from flask import Flask, request, Response
from twilio.twiml.voice_response import VoiceResponse

load_dotenv()

app = Flask(__name__)

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")
MY_PHONE_NUMBER = os.getenv("MY_PHONE_NUMBER")

client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)


def get_ngrok_url():
    try:
        data = requests.get("http://127.0.0.1:4040/api/tunnels").json()
        for t in data["tunnels"]:
            if "https" in t["public_url"]:
                return t["public_url"]
    except:
        return None


@app.route("/alert-call", methods=["POST"])
def alert_call():
    resp = VoiceResponse()
    resp.say("Alert. Dog attack detected.", voice="alice")
    return Response(str(resp), mimetype="application/xml")


def make_call(message="Dog attack detected"):

    ngrok_url = get_ngrok_url()

    if not ngrok_url:
        print("Ngrok not running")
        return

    webhook = f"{ngrok_url}/alert-call"

    print("Using webhook:", webhook)

    try:
        call = client.calls.create(
            to=MY_PHONE_NUMBER,
            from_=TWILIO_PHONE_NUMBER,
            url=webhook
        )

        print("CALL SENT:", call.sid)

    except Exception as e:
        print("CALL ERROR:")
        print(e)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)