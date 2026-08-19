"""
app/admin.py
-------------
Admin dashboard: overview stats, manage users, view all submitted job
advertisements and their fraud analysis reports.
"""

from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user

from app.models import (
    User,
    JobAdvertisement,
    FraudAnalysis,
    AnalysisReport,
    Feedback,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash("Admin access required.", "error")
            return redirect(url_for("main.dashboard"))
        return view_func(*args, **kwargs)
    return wrapped


@admin_bp.route("/")
@login_required
@admin_required
def dashboard():
    total_users = User.query.filter_by(role="job_seeker").count()
    total_jobs = JobAdvertisement.query.count()
    high_risk_count = FraudAnalysis.query.filter_by(risk_level="High").count()
    medium_risk_count = FraudAnalysis.query.filter_by(risk_level="Medium").count()
    low_risk_count = FraudAnalysis.query.filter_by(risk_level="Low").count()

    recent_jobs = (
        JobAdvertisement.query
        .order_by(JobAdvertisement.date_submitted.desc())
        .limit(10)
        .all()
    )

    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_jobs=total_jobs,
        high_risk_count=high_risk_count,
        medium_risk_count=medium_risk_count,
        low_risk_count=low_risk_count,
        recent_jobs=recent_jobs,
    )


@admin_bp.route("/api/statistics")
@login_required
@admin_required
def statistics_api():
    """
    Return dashboard statistics as JSON.

    The values are retrieved dynamically from the MySQL database
    through SQLAlchemy queries.
    """
    total_users = User.query.filter_by(role="job_seeker").count()
    total_jobs = JobAdvertisement.query.count()
    high_risk_count = FraudAnalysis.query.filter_by(risk_level="High").count()
    medium_risk_count = FraudAnalysis.query.filter_by(risk_level="Medium").count()
    low_risk_count = FraudAnalysis.query.filter_by(risk_level="Low").count()

    return jsonify({
        "total_users": total_users,
        "total_jobs": total_jobs,
        "high_risk": high_risk_count,
        "medium_risk": medium_risk_count,
        "low_risk": low_risk_count
    })


@admin_bp.route("/users")
@login_required
@admin_required
def users():
    all_users = (
        User.query
        .filter_by(role="job_seeker")
        .order_by(User.created_at.desc())
        .all()
    )
    return render_template("admin_users.html", users=all_users)


@admin_bp.route("/reports")
@login_required
@admin_required
def reports():
    jobs = (
        JobAdvertisement.query
        .order_by(JobAdvertisement.date_submitted.desc())
        .all()
    )
    return render_template("admin_reports.html", jobs=jobs)


@admin_bp.route("/report/<int:job_id>")
@login_required
@admin_required
def report_view(job_id):

    job = JobAdvertisement.query.get_or_404(job_id)

    analysis = (
        FraudAnalysis.query
        .filter_by(job_id=job_id)
        .order_by(FraudAnalysis.analysis_id.desc())
        .first()
    )

    report = None
    feedback = None

    if analysis:
        report = AnalysisReport.query.filter_by(
            analysis_id=analysis.analysis_id
        ).first()

        if report:
            feedback = Feedback.query.filter_by(
                report_id=report.report_id
            ).first()

    return render_template(
        "admin_report_view.html",
        job=job,
        analysis=analysis,
        report=report,
        feedback=feedback,
    )