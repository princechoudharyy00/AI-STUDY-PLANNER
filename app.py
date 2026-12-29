import os
from datetime import date, datetime, timedelta

from flask import Flask, jsonify, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash
from extensions import db

app = Flask(__name__)
app.config.from_object("config.Config")
db.init_app(app)

from models import ChatMessage, Reminder, StudyTask, Subject, User  # noqa: E402
from services.planner import build_plan  # noqa: E402
from services.tutor import ask_tutor  # noqa: E402


def fail(message, status=400):
    return jsonify({"error": message}), status


def current_user():
    uid = session.get("user_id")
    return db.session.get(User, uid) if uid else None


def authenticated(fn):
    from functools import wraps

    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not current_user():
            return fail("Please sign in to continue.", 401)
        return fn(*args, **kwargs)

    return wrapped


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/session")
def session_info():
    user = current_user()
    return jsonify({"authenticated": bool(user), "user": user.to_dict() if user else None,
                    "csrf": session.setdefault("csrf", os.urandom(24).hex())})


@app.before_request
def protect_mutations():
    if request.path.startswith("/api/") and request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        token = session.get("csrf")
        if token and request.headers.get("X-CSRF-Token") != token:
            return fail("Your session token expired. Refresh and try again.", 403)


@app.post("/api/register")
def register():
    data = request.get_json(silent=True) or {}
    name, email, password = (str(data.get(k, "")).strip() for k in ("name", "email", "password"))
    if len(name) < 2 or len(name) > 80:
        return fail("Please enter a name between 2 and 80 characters.")
    if "@" not in email or len(email) > 180:
        return fail("Please enter a valid email address.")
    if len(password) < 8:
        return fail("Use a password with at least 8 characters.")
    if User.query.filter_by(email=email.lower()).first():
        return fail("An account with that email already exists.", 409)
    user = User(name=name, email=email.lower(), password_hash=generate_password_hash(password))
    db.session.add(user)
    db.session.commit()
    session.clear()
    session["user_id"] = user.id
    session["csrf"] = os.urandom(24).hex()
    return jsonify({"user": user.to_dict(), "csrf": session["csrf"]}), 201


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    user = User.query.filter_by(email=str(data.get("email", "")).strip().lower()).first()
    if not user or not check_password_hash(user.password_hash, str(data.get("password", ""))):
        return fail("Email or password is incorrect.", 401)
    session.clear()
    session["user_id"] = user.id
    session["csrf"] = os.urandom(24).hex()
    return jsonify({"user": user.to_dict(), "csrf": session["csrf"]})


@app.post("/api/logout")
@authenticated
def logout():
    session.clear()
    return jsonify({"ok": True})


@app.route("/api/profile", methods=["GET", "PUT"])
@authenticated
def profile():
    user = current_user()
    if request.method == "GET":
        return jsonify(user.to_dict())
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", user.name)).strip()
    if len(name) < 2 or len(name) > 80:
        return fail("Name must be between 2 and 80 characters.")
    user.name = name
    user.level = str(data.get("level", user.level))[:80]
    user.daily_hours = max(1, min(16, int(data.get("daily_hours", user.daily_hours))))
    db.session.commit()
    return jsonify(user.to_dict())


@app.get("/api/dashboard")
@authenticated
def dashboard():
    user = current_user()
    tasks = StudyTask.query.filter_by(user_id=user.id).all()
    subjects = Subject.query.filter_by(user_id=user.id).all()
    today = date.today().isoformat()
    todays = [t.to_dict() for t in tasks if t.due_date == today]
    days = [(date.today() - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
    hours = {d: round(sum(t.duration for t in tasks if t.due_date == d and t.completed), 1) for d in days}
    reminders = Reminder.query.filter_by(user_id=user.id, done=False).order_by(Reminder.remind_at).limit(5).all()
    completed = sum(t.completed for t in tasks)
    streak = 0
    for i in range(365):
        d = (date.today() - timedelta(days=i)).isoformat()
        if any(t.completed and t.due_date == d for t in tasks):
            streak += 1
        elif i:
            break
    return jsonify({"user": user.to_dict(), "subjects": [s.to_dict() for s in subjects],
                    "tasks": [t.to_dict() for t in tasks], "today": todays,
                    "reminders": [r.to_dict() for r in reminders], "total_subjects": len(subjects),
                    "completed_tasks": completed, "task_count": len(tasks),
                    "study_hours": sum(hours.values()), "overall_progress": round(completed * 100 / max(1, len(tasks))),
                    "weekly": {"labels": [datetime.fromisoformat(d).strftime("%a") for d in days], "hours": list(hours.values())},
                    "streak": streak})


@app.route("/api/subjects", methods=["GET", "POST"])
@authenticated
def subjects():
    user = current_user()
    if request.method == "GET":
        return jsonify([s.to_dict() for s in Subject.query.filter_by(user_id=user.id).order_by(Subject.name).all()])
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    if not name or len(name) > 80:
        return fail("Subject name is required (up to 80 characters).")
    if Subject.query.filter_by(user_id=user.id, name=name).first():
        return fail("That subject is already in your list.", 409)
    subject = Subject(user_id=user.id, name=name, color=str(data.get("color", "#9b8cff"))[:20],
                      strength=str(data.get("strength", "balanced"))[:20],
                      exam_date=str(data.get("exam_date", ""))[:10] or None)
    db.session.add(subject)
    db.session.commit()
    return jsonify(subject.to_dict()), 201


@app.delete("/api/subjects/<int:sid>")
@authenticated
def delete_subject(sid):
    subject = Subject.query.filter_by(id=sid, user_id=current_user().id).first_or_404()
    StudyTask.query.filter_by(user_id=subject.user_id, subject_id=subject.id).delete()
    db.session.delete(subject)
    db.session.commit()
    return jsonify({"ok": True})


@app.post("/api/plan/generate")
@authenticated
def generate_plan():
    user = current_user()
    data = request.get_json(silent=True) or {}
    user.level = str(data.get("level", user.level))[:80]
    user.daily_hours = max(1, min(16, int(data.get("daily_hours", user.daily_hours))))
    subjects = Subject.query.filter_by(user_id=user.id).all()
    if not subjects:
        return fail("Add at least one subject before generating your plan.")
    start = date.today()
    plan = build_plan(subjects, user.daily_hours, start, int(data.get("days", 7)))
    for item in plan:
        s = next(s for s in subjects if s.name == item["subject"])
        db.session.add(StudyTask(user_id=user.id, subject_id=s.id, title=item["title"],
                                 due_date=item["date"], start_time=item["start"], duration=item["duration"],
                                 completed=False, notes=item["notes"]))
    db.session.commit()
    return jsonify({"created": len(plan), "tasks": [t.to_dict() for t in StudyTask.query.filter_by(user_id=user.id).order_by(StudyTask.due_date, StudyTask.start_time).all()]})


@app.route("/api/tasks", methods=["GET", "POST"])
@authenticated
def tasks():
    user = current_user()
    if request.method == "GET":
        query = StudyTask.query.filter_by(user_id=user.id)
        day = request.args.get("date")
        if day:
            query = query.filter_by(due_date=day)
        return jsonify([t.to_dict() for t in query.order_by(StudyTask.due_date, StudyTask.start_time).all()])
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    subject = Subject.query.filter_by(id=data.get("subject_id"), user_id=user.id).first()
    day = str(data.get("due_date", date.today().isoformat()))[:10]
    if not title or not subject:
        return fail("A task title and valid subject are required.")
    try:
        datetime.strptime(day, "%Y-%m-%d")
        duration = float(data.get("duration", 1))
        if not 0.25 <= duration <= 12:
            raise ValueError()
    except (ValueError, TypeError):
        return fail("Enter a valid date and duration between 0.25 and 12 hours.")
    task = StudyTask(user_id=user.id, subject_id=subject.id, title=title[:160], due_date=day,
                     start_time=str(data.get("start_time", "09:00"))[:5], duration=duration,
                     notes=str(data.get("notes", ""))[:500])
    db.session.add(task)
    db.session.commit()
    return jsonify(task.to_dict()), 201


@app.route("/api/tasks/<int:tid>", methods=["PATCH", "DELETE"])
@authenticated
def task_item(tid):
    task = StudyTask.query.filter_by(id=tid, user_id=current_user().id).first_or_404()
    if request.method == "DELETE":
        db.session.delete(task)
        db.session.commit()
        return jsonify({"ok": True})
    data = request.get_json(silent=True) or {}
    if "completed" in data:
        task.completed = bool(data["completed"])
    if "title" in data:
        task.title = str(data["title"]).strip()[:160]
    if "due_date" in data:
        task.due_date = str(data["due_date"])[:10]
    if "duration" in data:
        task.duration = max(.25, min(12, float(data["duration"])))
    db.session.commit()
    return jsonify(task.to_dict())


@app.route("/api/reminders", methods=["GET", "POST"])
@authenticated
def reminders():
    user = current_user()
    if request.method == "GET":
        return jsonify([r.to_dict() for r in Reminder.query.filter_by(user_id=user.id).order_by(Reminder.remind_at).all()])
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    if not title:
        return fail("Reminder title is required.")
    reminder = Reminder(user_id=user.id, title=title[:160], remind_at=str(data.get("remind_at", ""))[:16],
                        notes=str(data.get("notes", ""))[:500])
    db.session.add(reminder)
    db.session.commit()
    return jsonify(reminder.to_dict()), 201


@app.route("/api/reminders/<int:rid>", methods=["PATCH", "DELETE"])
@authenticated
def reminder_item(rid):
    item = Reminder.query.filter_by(id=rid, user_id=current_user().id).first_or_404()
    if request.method == "DELETE":
        db.session.delete(item)
        db.session.commit()
        return jsonify({"ok": True})
    item.done = bool((request.get_json(silent=True) or {}).get("done", True))
    db.session.commit()
    return jsonify(item.to_dict())


@app.route("/api/chat", methods=["GET", "POST", "DELETE"])
@authenticated
def chat():
    user = current_user()
    if request.method == "GET":
        messages = ChatMessage.query.filter_by(user_id=user.id).order_by(ChatMessage.created_at).all()
        return jsonify({"messages": [m.to_dict() for m in messages], "mode": "openai" if os.getenv("OPENAI_API_KEY") else "demo"})
    if request.method == "DELETE":
        ChatMessage.query.filter_by(user_id=user.id).delete()
        db.session.commit()
        return jsonify({"ok": True})
    data = request.get_json(silent=True) or {}
    prompt = str(data.get("message", "")).strip()
    if not prompt or len(prompt) > 6000:
        return fail("Enter a message up to 6,000 characters.")
    prior = ChatMessage.query.filter_by(user_id=user.id).order_by(ChatMessage.created_at.desc()).limit(12).all()
    history = [{"role": m.role, "content": m.content} for m in reversed(prior)]
    reply, mode = ask_tutor(prompt, history)
    db.session.add(ChatMessage(user_id=user.id, role="user", content=prompt))
    db.session.add(ChatMessage(user_id=user.id, role="assistant", content=reply))
    db.session.commit()
    return jsonify({"reply": reply, "mode": mode})


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(host="0.0.0.0",port=5000,debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
