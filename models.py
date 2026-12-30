from datetime import datetime, date
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='staff') # admin / staff
    team_id = db.Column(db.Integer, db.ForeignKey('team.id'))
    phone = db.Column(db.String(20))
    active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    team = db.relationship('Team', back_populates='members', foreign_keys=[team_id])
    def set_password(self, password): self.password_hash = generate_password_hash(password)
    def check_password(self, password): return check_password_hash(self.password_hash, password)

class Team(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.String(255))
    members = db.relationship('User', back_populates='team', foreign_keys='User.team_id')

class Client(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_code = db.Column(db.String(30), unique=True, nullable=False)
    name = db.Column(db.String(160), nullable=False)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    category = db.Column(db.String(80), default='Business')
    gstin = db.Column(db.String(20))
    notes = db.Column(db.Text)
    team_id = db.Column(db.Integer, db.ForeignKey('team.id'))
    assigned_user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    status = db.Column(db.String(40), default='Active')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    team = db.relationship('Team')
    assigned_user = db.relationship('User', foreign_keys=[assigned_user_id])

class ComplianceTask(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    task_type = db.Column(db.String(50), default='GST')
    due_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(40), default='Not Started')
    assigned_user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    reminder_days = db.Column(db.Integer, default=3)
    last_reminded_on = db.Column(db.Date)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    client = db.relationship('Client')
    assigned_user = db.relationship('User', foreign_keys=[assigned_user_id])

class TaskUpdate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('compliance_task.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    old_status = db.Column(db.String(40))
    new_status = db.Column(db.String(40), nullable=False)
    note = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    task = db.relationship('ComplianceTask')
    user = db.relationship('User')

class OfficeReport(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    report_type = db.Column(db.String(60), default='Client Work')
    content = db.Column(db.Text, nullable=False)
    created_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    status = db.Column(db.String(30), default='Pending Approval')
    ca_comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_at = db.Column(db.DateTime)
    created_by = db.relationship('User')

class ReminderLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('compliance_task.id'))
    recipient = db.Column(db.String(30), nullable=False)
    channel = db.Column(db.String(20), default='WhatsApp')
    status = db.Column(db.String(30), nullable=False)
    detail = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    task = db.relationship('ComplianceTask')

class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    action = db.Column(db.String(160), nullable=False)
    details = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User')
