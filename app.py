from flask import Flask, render_template, request, jsonify
from triage_engine import TriageEngine
from datetime import datetime
import uuid

app = Flask(__name__)
engine = TriageEngine()

# In-memory patient store
patients = {}

def seed_patients():
    """Pre-load demo patients"""
    demo = [
        {
            "name": "Rajan Mehta", "age": 62, "gender": "M",
            "chief_complaint": "Chest pain radiating to left arm, sweating",
            "heart_rate": 108, "systolic_bp": 155, "spo2": 94,
            "temperature": 37.1, "resp_rate": 22, "gcs": 15
        },
        {
            "name": "Ananya Singh", "age": 8, "gender": "F",
            "chief_complaint": "High fever, neck stiffness, petechial rash",
            "heart_rate": 130, "systolic_bp": 95, "spo2": 97,
            "temperature": 40.1, "resp_rate": 24, "gcs": 14
        },
        {
            "name": "Priya Sharma", "age": 34, "gender": "F",
            "chief_complaint": "Difficulty breathing, wheezing, cannot speak full sentences",
            "heart_rate": 118, "systolic_bp": 130, "spo2": 91,
            "temperature": 37.4, "resp_rate": 28, "gcs": 15
        },
        {
            "name": "Sunita Rao", "age": 71, "gender": "F",
            "chief_complaint": "Sudden confusion, slurred speech, facial drooping",
            "heart_rate": 88, "systolic_bp": 178, "spo2": 96,
            "temperature": 36.9, "resp_rate": 16, "gcs": 13
        },
        {
            "name": "Dinesh Kumar", "age": 55, "gender": "M",
            "chief_complaint": "Worst headache of my life, sudden onset",
            "heart_rate": 96, "systolic_bp": 162, "spo2": 97,
            "temperature": 37.0, "resp_rate": 16, "gcs": 15
        },
        {
            "name": "Arvind Patel", "age": 45, "gender": "M",
            "chief_complaint": "Severe right lower abdominal pain, fever, vomiting",
            "heart_rate": 102, "systolic_bp": 118, "spo2": 97,
            "temperature": 38.9, "resp_rate": 18, "gcs": 15
        },
        {
            "name": "Karan Iyer", "age": 28, "gender": "M",
            "chief_complaint": "Twisted ankle after playing cricket, mild swelling",
            "heart_rate": 78, "systolic_bp": 122, "spo2": 99,
            "temperature": 36.8, "resp_rate": 14, "gcs": 15
        },
        {
            "name": "Meera Joshi", "age": 22, "gender": "F",
            "chief_complaint": "Sore throat, mild fever, body aches since 2 days",
            "heart_rate": 88, "systolic_bp": 112, "spo2": 98,
            "temperature": 38.2, "resp_rate": 15, "gcs": 15
        },
    ]
    import random
    for i, d in enumerate(demo):
        pid = str(uuid.uuid4())[:8].upper()
        result = engine.assess(d)
        patients[pid] = {
            "id": pid,
            "arrival_time": datetime.now().isoformat(),
            "arrival_minutes_ago": random.randint(2, 65),
            "status": "waiting",
            **d,
            **result
        }

seed_patients()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/patients", methods=["GET"])
def get_patients():
    sorted_pts = sorted(
        [p for p in patients.values() if p["status"] == "waiting"],
        key=lambda x: (x["priority"], x["arrival_minutes_ago"])
    )
    return jsonify(sorted_pts)


@app.route("/api/patients", methods=["POST"])
def add_patient():
    data = request.json
    required = ["name", "age", "chief_complaint", "heart_rate", "systolic_bp", "spo2", "temperature"]
    for field in required:
        if field not in data:
            return jsonify({"error": f"Missing field: {field}"}), 400

    pid = str(uuid.uuid4())[:8].upper()
    result = engine.assess(data)
    patient = {
        "id": pid,
        "arrival_time": datetime.now().isoformat(),
        "arrival_minutes_ago": 0,
        "status": "waiting",
        "gender": data.get("gender", "U"),
        "resp_rate": data.get("resp_rate", 16),
        "gcs": data.get("gcs", 15),
        **data,
        **result
    }
    patients[pid] = patient
    return jsonify(patient), 201


@app.route("/api/patients/<pid>/admit", methods=["POST"])
def admit_patient(pid):
    if pid not in patients:
        return jsonify({"error": "Patient not found"}), 404
    patients[pid]["status"] = "admitted"
    return jsonify({"message": f"Patient {pid} admitted"})


@app.route("/api/patients/<pid>/escalate", methods=["POST"])
def escalate_patient(pid):
    if pid not in patients:
        return jsonify({"error": "Patient not found"}), 404
    p = patients[pid]
    if p["priority"] > 1:
        p["priority"] -= 1
        p["priority_label"] = f"P{p['priority']}"
        p["severity"] = engine.priority_to_severity(p["priority"])
    return jsonify(p)


@app.route("/api/stats", methods=["GET"])
def get_stats():
    waiting = [p for p in patients.values() if p["status"] == "waiting"]
    admitted = [p for p in patients.values() if p["status"] == "admitted"]
    critical = [p for p in waiting if p["priority"] == 1]
    avg_wait = round(sum(p["arrival_minutes_ago"] for p in waiting) / max(len(waiting), 1))
    return jsonify({
        "waiting": len(waiting),
        "admitted": len(admitted),
        "critical": len(critical),
        "avg_wait_minutes": avg_wait,
        "total": len(patients)
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)