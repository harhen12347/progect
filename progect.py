"""Student portal Flask app for AnonymousLine."""
from flask import Flask, render_template, request, redirect, url_for, flash, session
from shared.db import SessionLocal, init_db
from shared.models import Report
from shared.utils import encrypt_email
import os
import uuid
from shared.utils import audit_log

# simple audit path
AUDIT_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "audit.log")

def create_app():
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.secret_key = os.environ.get("FLASK_SECRET") or "dev-secret"
    init_db()

    @app.route("/", methods=["GET"])
    def index():
        # simple CSRF token for the form
        token = str(uuid.uuid4())
        session['csrf_token'] = token
        return render_template("index.html", csrf_token=token)

    @app.route("/submit", methods=["POST"])
    def submit():
        email = request.form.get("email", "").strip()
        concern_type = request.form.get("concern_type", "").strip()
        description = request.form.get("description", "").strip()

        # Basic validation
        if not concern_type or not description:
            flash("Please complete the required fields.")
            return redirect(url_for("index"))

        # basic CSRF validation
        form_token = request.form.get('csrf_token')
        if not form_token or session.get('csrf_token') != form_token:
            flash('Invalid request')
            return redirect(url_for('index'))

        db = SessionLocal()
        try:
            enc = encrypt_email(email) if email else None
            rpt = Report(email_encrypted=enc, concern_type=concern_type, description=description)
            db.add(rpt)
            db.commit()
            audit_log(AUDIT_PATH, f"report_submit:concern={concern_type}")
        finally:
            db.close()

        return redirect(url_for("thankyou"))

    @app.route("/thankyou")
    def thankyou():
        return render_template("thankyou.html")

    return app

if __name__ == "__main__":
    create_app().run(debug=True)
