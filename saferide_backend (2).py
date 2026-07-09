from flask import Flask, request, jsonify
import africastalking
import time

app = Flask(__name__)

# ---- Africa's Talking setup ----
# Replace with your actual sandbox credentials
USERNAME = "sandbox"
API_KEY = "YOUR_API_KEY_HERE"

africastalking.initialize(USERNAME, API_KEY)
sms = africastalking.SMS

# Rider's phone number to notify in case of a crash event
# In a real system this would be looked up per-device/policy
RIDER_PHONE = "+2547XXXXXXXX"

# ---- In-memory state (fine for a hackathon demo) ----
rider_state = {
    "risk_score": 0,
    "harsh_events": 0,
    "total_events": 0,
    "last_event": None,
}

HARSH_BRAKE_THRESHOLD = 3.5    # arbitrary "g-force" style threshold for demo
CRASH_THRESHOLD = 7.0          # anything above this triggers a crash response


@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "SafeRide backend running"})


@app.route("/sensor-data", methods=["POST"])
def sensor_data():
    """
    Expects JSON like:
    { "accel": 8.2, "speed": 45 }
    accel = simulated acceleration/deceleration spike magnitude
    speed = simulated current speed (optional, for logging/context)
    """
    data = request.get_json(force=True)
    accel = data.get("accel", 0)
    speed = data.get("speed", 0)

    rider_state["total_events"] += 1
    rider_state["last_event"] = {"accel": accel, "speed": speed, "time": time.time()}

    event_type = "normal"

    if accel >= CRASH_THRESHOLD:
        event_type = "crash"
        rider_state["risk_score"] += 10
        trigger_sms_alert()
    elif accel >= HARSH_BRAKE_THRESHOLD:
        event_type = "harsh_brake"
        rider_state["harsh_events"] += 1
        rider_state["risk_score"] += 2

    return jsonify({
        "received": data,
        "event_type": event_type,
        "risk_score": rider_state["risk_score"]
    })


@app.route("/status", methods=["GET"])
def status():
    return jsonify(rider_state)


def trigger_sms_alert():
    """
    Sends an SMS alert via Africa's Talking when a crash-level event is detected.
    """
    message = (
        "SafeRide Alert: A crash has been detected on your registered boda boda. "
        "Emergency contacts and your insurance provider have been notified. "
        "Claim reference auto-generated. Stay safe."
    )
    try:
        response = sms.send(message, [RIDER_PHONE])
        print("SMS alert sent:", response)
    except Exception as e:
        print("SMS send failed:", e)


import os

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
