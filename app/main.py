"""
app/main.py
------------
Job seeker side: dashboard, submitting a job ad for analysis, viewing
the fraud analysis result, and leaving feedback on a report.
"""

import sys
import os
from playwright.sync_api import sync_playwright
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user

from app import db
from app.models import (
    JobAdvertisement, JobCategory, FraudAnalysis,
    AnalysisReport, Feedback, Notification, UserActivity
)

import trafilatura
from bs4 import BeautifulSoup
# Make ml/ importable
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "ml"))

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    return render_template("index.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    jobs = (
        JobAdvertisement.query
        .filter_by(user_id=current_user.user_id)
        .order_by(JobAdvertisement.date_submitted.desc())
        .all()
    )
    unread_count = Notification.query.filter_by(
        user_id=current_user.user_id, is_read=False
    ).count()
    return render_template("dashboard.html", jobs=jobs, unread_count=unread_count)


@main_bp.route("/submit-job", methods=["GET", "POST"])
@login_required
def submit_job():
    categories = JobCategory.query.order_by(JobCategory.category_name).all()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        company = request.form.get("company", "").strip()
        description = request.form.get("description", "").strip()
        requirements = request.form.get("requirements", "").strip()
        benefits = request.form.get("benefits", "").strip()

        employment_type = request.form.get("employment_type", "").strip()
        required_experience = request.form.get("required_experience", "").strip()
        required_education = request.form.get("required_education", "").strip()
        industry = request.form.get("industry", "").strip()
        job_function = request.form.get("job_function", "").strip()

        category_id = request.form.get("category_id") or None

        telecommuting = 1 if request.form.get("telecommuting") else 0
        has_company_logo = 1 if request.form.get("has_company_logo") else 0

        if not title or not description:
            flash("Job title and description are required.", "error")
            return render_template("submit_job.html", categories=categories)

        job = JobAdvertisement(
            user_id=current_user.user_id,
            category_id=category_id,
            title=title,
            company=company,
            description=description,
            requirements=requirements,
            benefits=benefits,
            employment_type=employment_type,
            required_experience=required_experience,
            required_education=required_education,
            industry=industry,
            job_function=job_function,
            status="pending",
        )

        db.session.add(job)
        db.session.commit()

        # ---------- Run ML model ----------
        try:
            from predict import predict_fraud

            result = predict_fraud({
                "title": title,
                "company_profile": company,
                "description": description,
                "requirements": requirements,
                "benefits": benefits,
                "employment_type": employment_type,
                "required_experience": required_experience,
                "required_education": required_education,
                "industry": industry,
                "function": job_function,
                "telecommuting": telecommuting,
                "has_company_logo": has_company_logo,
                "has_questions": 0,
            })

        except FileNotFoundError:
            flash(
                "The fraud detection model hasn't been trained yet. "
                "Run `python ml/train_model.py` first, then try again.",
                "error",
            )
            return redirect(url_for("main.dashboard"))

        job.status = "analyzed"

        analysis = FraudAnalysis(
            job_id=job.job_id,
            fraud_score=result["fraud_score"],
            risk_level=result["risk_level"],
            model_version="v1.0",
        )

        db.session.add(analysis)
        db.session.commit()

        summary, recommendation = build_report_text(result, job)

        report = AnalysisReport(
            analysis_id=analysis.analysis_id,
            summary=summary,
            recommendation=recommendation,
        )

        db.session.add(report)

        db.session.add(Notification(
    user_id=current_user.user_id,
    job_id=job.job_id,
    message=f'Analysis complete for "{job.title}" — risk level: {result["risk_level"]}.',
))
        

        db.session.add(
            UserActivity(
                user_id=current_user.user_id,
                action="Submitted job advertisement for analysis",
                details=job.title,
            )
        )

        db.session.commit()

        flash("Job advertisement analyzed successfully.", "success")
        return redirect(url_for("main.job_result", job_id=job.job_id))

    return render_template("submit_job.html", categories=categories)

@main_bp.route("/extract-job", methods=["POST"])
@login_required
def extract_job():

    data = request.get_json()
    url = data.get("url")

    if not url:
        return jsonify({
            "success": False,
            "error": "Please enter a URL."
        })

    try:
        with sync_playwright() as p:

            browser = p.chromium.launch(headless=True)

            page = browser.new_page(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/138 Safari/537.36"
            )

            page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=8000
            )

            page.wait_for_timeout(1000)

            html = page.content()

            browser.close()

        soup = BeautifulSoup(html, "html.parser")

        # ---------------- Title ----------------

        title = ""

        if soup.title:
            title = soup.title.get_text(strip=True)

        og_title = soup.find("meta", property="og:title")

        if og_title:
            title = og_title.get("content", title)

        # ---------------- Company ----------------

        company = ""

        site_name = soup.find("meta", property="og:site_name")

        if site_name:
            company = site_name.get("content", "")

        # ---------------- Description ----------------

        description = trafilatura.extract(html)

        if not description:
            description = soup.get_text(" ", strip=True)

        blocked_text = (title + " " + description).lower()

        if (
            "one moment" in blocked_text
            or "being verified" in blocked_text
            or "checking your browser" in blocked_text
            or "cloudflare" in blocked_text
        ):
            return jsonify({
                "success": False,
                "error": "This website blocks automated extraction. Please copy and paste the job description manually."
            })

        lower = description.lower()

        # ---------------- Requirements ----------------

        requirements = ""

        for keyword in [
            "requirements",
            "qualifications",
            "minimum qualifications",
            "preferred qualifications"
        ]:
            index = lower.find(keyword)

            if index != -1:
                requirements = description[index:index + 2500]
                break

        # ---------------- Benefits ----------------

        benefits = ""

        for keyword in [
            "benefits",
            "salary",
            "compensation",
            "perks"
        ]:
            index = lower.find(keyword)

            if index != -1:
                benefits = description[index:index + 1500]
                break

        # ---------------- Employment Type ----------------

        employment_type = ""

        for option in [
            "full-time",
            "part-time",
            "contract",
            "temporary",
            "internship"
        ]:
            if option in lower:
                employment_type = option.title()
                break

        # ---------------- Required Experience ----------------

        required_experience = ""

        experience_map = {
            "internship": "Internship",
            "entry level": "Entry level",
            "associate": "Associate",
            "mid-senior": "Mid-Senior level",
            "senior": "Mid-Senior level",
            "director": "Director",
            "executive": "Executive",
        }

        for keyword, value in experience_map.items():
            if keyword in lower:
                required_experience = value
                break

        # ---------------- Required Education ----------------

        required_education = ""

        education_map = {
            "high school": "High School",
            "associate degree": "Associate Degree",
            "associate's degree": "Associate Degree",
            "bachelor": "Bachelor's Degree",
            "master": "Master's Degree",
            "phd": "Doctorate",
            "doctorate": "Doctorate",
        }

        for keyword, value in education_map.items():
            if keyword in lower:
                required_education = value
                break

        # ---------------- Industry ----------------

        industry = ""

        industry_keywords = [
            "Information Technology",
            "Finance",
            "Healthcare",
            "Engineering",
            "Education",
            "Marketing",
            "Human Resources",
            "Sales"
        ]

        for item in industry_keywords:
            if item.lower() in lower:
                industry = item
                break

        # ---------------- Job Function ----------------

        job_function = ""

        function_keywords = [
            "Software Engineering",
            "Accounting",
            "Marketing",
            "Sales",
            "Human Resources",
            "Customer Service",
            "Finance",
            "Administration"
        ]

        for item in function_keywords:
            if item.lower() in lower:
                job_function = item
                break

        return jsonify({
            "success": True,
            "title": title,
            "company": company,
            "description": description,
            "requirements": requirements,
            "benefits": benefits,
            "employment_type": employment_type,
            "required_experience": required_experience,
            "required_education": required_education,
            "industry": industry,
            "job_function": job_function
        })

    except Exception as e:

        print("ERROR:", e)

        return jsonify({
            "success": False,
            "error": "This website took too long to respond or doesn't allow automatic extraction. Please paste the job description manually."
        })
    
def build_report_text(result, job):
    risk = result["risk_level"]
    score_pct = round(result["fraud_score"] * 100, 1)
 
    if risk == "High":
        summary = (
            f'This job posting ("{job.title}") shows a high concentration of patterns '
            f"commonly associated with fraudulent job advertisements, with a fraud "
            f"probability of {score_pct}%."
        )
        recommendation = (
            "Exercise strong caution. Do not send money, pay registration or "
            "training fees, or share sensitive personal/banking information. "
            "Verify the company independently before proceeding."
        )
    elif risk == "Medium":
        summary = (
            f'This job posting ("{job.title}") shows some indicators associated with '
            f"potentially fraudulent postings, with a fraud probability of {score_pct}%."
        )
        recommendation = (
            "Proceed carefully. Research the company, confirm the recruiter's "
            "identity, and avoid any request for upfront payment before "
            "engaging further."
        )
    else:
        summary = (
            f'This job posting ("{job.title}") shows few or no indicators typically '
            f"associated with fraudulent postings, with a fraud probability of {score_pct}%."
        )
        recommendation = (
            "This posting appears low-risk. Standard job-search precautions "
            "still apply — never pay to apply for a job."
        )
    return summary, recommendation


@main_bp.route("/job/<int:job_id>")
@login_required
def job_result(job_id):
    job = JobAdvertisement.query.get_or_404(job_id)

    if job.user_id != current_user.user_id and not current_user.is_admin:
        flash("You do not have access to that job report.", "error")
        return redirect(url_for("main.dashboard"))

    analysis = FraudAnalysis.query.filter_by(job_id=job.job_id).order_by(
        FraudAnalysis.analysis_date.desc()
    ).first()
    report = analysis.report if analysis else None
    existing_feedback = None
    if report:
        existing_feedback = Feedback.query.filter_by(
            report_id=report.report_id, user_id=current_user.user_id
        ).first()

    return render_template(
        "job_result.html",
        job=job,
        analysis=analysis,
        report=report,
        existing_feedback=existing_feedback,
    )


@main_bp.route("/job/<int:job_id>/feedback", methods=["POST"])
@login_required
def submit_feedback(job_id):
    job = JobAdvertisement.query.get_or_404(job_id)
    if job.user_id != current_user.user_id:
        flash("You do not have access to that job report.", "error")
        return redirect(url_for("main.dashboard"))

    analysis = FraudAnalysis.query.filter_by(job_id=job.job_id).first()
    if not analysis or not analysis.report:
        flash("No report found for this job.", "error")
        return redirect(url_for("main.dashboard"))

    rating = request.form.get("rating", type=int)
    feedback_text = request.form.get("feedback_text", "").strip()

    feedback = Feedback(
        report_id=analysis.report.report_id,
        user_id=current_user.user_id,
        feedback_text=feedback_text,
        rating=rating,
    )
    db.session.add(feedback)
    db.session.commit()

    flash("Thanks for your feedback!", "success")
    return redirect(url_for("main.job_result", job_id=job.job_id))


@main_bp.route("/notifications")
@login_required
def notifications():
    notes = Notification.query.filter_by(user_id=current_user.user_id).order_by(
        Notification.created_at.desc()
    ).all()
    Notification.query.filter_by(user_id=current_user.user_id, is_read=False).update(
        {"is_read": True}
    )
    db.session.commit()
    return render_template("notifications.html", notes=notes)
