"""
app/models.py
--------------
SQLAlchemy models mapping directly onto the schema in database/schema.sql
(which matches the Chapter Four ERD - Figure 4.8).
"""

from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from app import db, login_manager


class User(UserMixin, db.Model):
    __tablename__ = "user"

    user_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum("job_seeker", "admin", name="user_role"), default="job_seeker", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    job_ads = db.relationship("JobAdvertisement", backref="submitted_by", lazy=True)

    # Flask-Login expects an attribute called `id`
    def get_id(self):
        return str(self.user_id)

    def set_password(self, raw_password):
        self.password = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password, raw_password)

    @property
    def is_admin(self):
        return self.role == "admin"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class UserActivity(db.Model):
    __tablename__ = "user_activity"

    activity_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.user_id"), nullable=False)
    action = db.Column(db.String(150), nullable=False)
    activity_time = db.Column(db.DateTime, default=datetime.utcnow)
    details = db.Column(db.Text)


class JobCategory(db.Model):
    __tablename__ = "job_category"

    category_id = db.Column(db.Integer, primary_key=True)
    category_name = db.Column(db.String(100), unique=True, nullable=False)


class JobAdvertisement(db.Model):
    __tablename__ = "job_advertisement"

    job_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.user_id"), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("job_category.category_id"))

    title = db.Column(db.String(255), nullable=False)
    company = db.Column(db.String(255))

    employment_type = db.Column(db.String(50))
    required_experience = db.Column(db.String(100))
    required_education = db.Column(db.String(100))
    industry = db.Column(db.String(150))
    job_function = db.Column(db.String(150))

    description = db.Column(db.Text, nullable=False)
    requirements = db.Column(db.Text)
    benefits = db.Column(db.Text)

    date_submitted = db.Column(db.DateTime, default=datetime.utcnow)

    status = db.Column(
        db.Enum("pending", "analyzed", name="job_status"),
        default="pending",
        nullable=False
    )

    category = db.relationship("JobCategory", backref="job_ads", lazy=True)
    analyses = db.relationship("FraudAnalysis", backref="job", lazy=True, cascade="all, delete-orphan")


class FraudAnalysis(db.Model):
    __tablename__ = "fraud_analysis"

    analysis_id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey("job_advertisement.job_id"), nullable=False)
    fraud_score = db.Column(db.Float, nullable=False)
    risk_level = db.Column(db.Enum("Low", "Medium", "High", name="risk_level"), nullable=False)
    analysis_date = db.Column(db.DateTime, default=datetime.utcnow)
    model_version = db.Column(db.String(50), nullable=False)

    report = db.relationship("AnalysisReport", backref="analysis", uselist=False, cascade="all, delete-orphan")


class AnalysisReport(db.Model):
    __tablename__ = "analysis_report"

    report_id = db.Column(db.Integer, primary_key=True)
    analysis_id = db.Column(db.Integer, db.ForeignKey("fraud_analysis.analysis_id"), nullable=False)
    summary = db.Column(db.Text, nullable=False)
    recommendation = db.Column(db.Text, nullable=False)
    generated_at = db.Column(db.DateTime, default=datetime.utcnow)

    feedback_entries = db.relationship("Feedback", backref="report", lazy=True, cascade="all, delete-orphan")


class Feedback(db.Model):
    __tablename__ = "feedback"

    feedback_id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.Integer, db.ForeignKey("analysis_report.report_id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.user_id"), nullable=False)
    feedback_text = db.Column(db.Text)
    rating = db.Column(db.SmallInteger)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Notification(db.Model):
    __tablename__ = "notification"

    notification_id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.user_id"),
        nullable=False
    )

    job_id = db.Column(
        db.Integer,
        db.ForeignKey("job_advertisement.job_id"),
        nullable=True
    )

    message = db.Column(db.String(500), nullable=False)

    is_read = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )
