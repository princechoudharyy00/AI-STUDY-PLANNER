from datetime import datetime

from extensions import db


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    level = db.Column(db.String(80), default="College")
    daily_hours = db.Column(db.Integer, default=3)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {"id": self.id, "name": self.name, "email": self.email,
                "level": self.level, "daily_hours": self.daily_hours}


class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False)
    color = db.Column(db.String(20), default="#9b8cff")
    strength = db.Column(db.String(20), default="balanced")
    exam_date = db.Column(db.String(10))

    def to_dict(self):
        return {"id": self.id, "name": self.name, "color": self.color,
                "strength": self.strength, "exam_date": self.exam_date}


class StudyTask(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id", ondelete="CASCADE"), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    due_date = db.Column(db.String(10), nullable=False, index=True)
    start_time = db.Column(db.String(5), default="09:00")
    duration = db.Column(db.Float, default=1)
    completed = db.Column(db.Boolean, default=False)
    notes = db.Column(db.String(500), default="")
    subject = db.relationship("Subject")

    def to_dict(self):
        return {"id": self.id, "subject_id": self.subject_id, "subject": self.subject.name,
                "color": self.subject.color, "title": self.title, "due_date": self.due_date,
                "start_time": self.start_time, "duration": self.duration,
                "completed": self.completed, "notes": self.notes}


class Reminder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    remind_at = db.Column(db.String(16), nullable=False)
    notes = db.Column(db.String(500), default="")
    done = db.Column(db.Boolean, default=False)

    def to_dict(self):
        return {"id": self.id, "title": self.title, "remind_at": self.remind_at,
                "notes": self.notes, "done": self.done}


class ChatMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    role = db.Column(db.String(20), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {"id": self.id, "role": self.role, "content": self.content,
                "created_at": self.created_at.isoformat() + "Z"}
