# AI-Powered Fake Job Detection Platform

Final year project — Python, Flask, MySQL, Scikit-learn.

## Project structure

```
fakejob_platform/
├── database/
│   └── schema.sql          <- Already run in MySQL Workbench ✅
├── data/
│   └── sample_seed.csv     <- Small sample dataset (testing only)
├── ml/
│   ├── preprocessing.py    <- Text cleaning + feature extraction
│   ├── train_model.py      <- Trains the fraud-detection classifier
│   └── predict.py          <- Used by the Flask app to score new job posts
├── app/
│   ├── __init__.py         <- Flask app factory
│   ├── models.py           <- Database tables (SQLAlchemy)
│   ├── auth.py              <- Register / login / logout
│   ├── main.py              <- Dashboard, job submission, results, feedback
│   ├── admin.py             <- Admin dashboard, users, reports
│   ├── templates/           <- HTML pages
│   └── static/css/          <- Styling
├── scripts/
│   └── create_admin.py     <- Creates your admin login
├── run.py                   <- Starts the app
├── requirements.txt
├── .env.example             <- Copy to .env and fill in your MySQL password
└── README.md
```

## First-time setup (do this once)

Open this folder's terminal in VS Code and run:

```
# 1. Create a virtual environment
python -m venv venv

# 2. Activate it (Windows)
venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```

## Configure your database password

1. Find the file `.env.example` in this folder
2. Make a copy of it and rename the copy to exactly `.env`
3. Open `.env` and replace `your_mysql_root_password_here` with the actual
   MySQL root password you set during installation

## Train the fraud detection model (required before running the app)

```
cd ml
python train_model.py
cd ..
```

This creates `ml/model.joblib` and `ml/vectorizer.joblib`. Without these
files, submitting a job post for analysis will show an error telling you
to run this step.

By default this trains on the small sample dataset (`data/sample_seed.csv`)
just to prove everything works. For real accuracy numbers to report in
Chapter Five, download the full EMSCAD dataset from:

- Kaggle: https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction
- HuggingFace: https://huggingface.co/datasets/victor/real-or-fake-fake-jobposting-prediction

...save it as `data/fake_job_postings.csv`, then re-run `train_model.py` —
it automatically detects and uses the real file instead.

## Create your admin account

```
python scripts/create_admin.py
```

Follow the prompts to set an admin name, email, and password. Log in with
this account at `/login` and you'll be taken to the admin dashboard instead
of the regular job seeker dashboard.

## Run the app

```
python run.py
```

Then open **http://127.0.0.1:5000** in your browser.

## What you can do once it's running

- **Register** a normal account at `/register`
- **Log in** and submit a job posting at `/submit-job` for a fraud analysis
- View the **risk score, summary, and recommendation** on the results page
- Leave **feedback** on a report
- Log in with your **admin** account to see platform-wide stats, all
  registered users, and every submitted report

Backend and Statistics API
Backend

The backend is developed using Python and Flask. It handles user authentication, job advertisement submission, fraud analysis, database operations, reports, feedback, notifications, and administrator functions.
The backend is started using:
python run.py

The application will be available at:

http://127.0.0.1:5000

Database

The system uses MySQL as its relational database.

Host: localhost
Port: 3306
Database name: fake_job_detection
Username: root

The database schema is provided in:

database/schema.sql

The Flask application connects to MySQL using SQLAlchemy.

Statistics API Endpoint

The administrator statistics are available through the following protected API endpoint:

GET /admin/api/statistics

When the application is running locally:

http://127.0.0.1:5000/admin/api/statistics

The endpoint requires an authenticated administrator account and returns the current platform statistics in JSON format.

Example response:

{
    "total_users": 3,
    "total_jobs": 15,
    "high_risk": 1,
    "medium_risk": 3,
    "low_risk": 11
}
How the Backend Retrieves the Statistics

The statistics displayed on the administrator dashboard are retrieved dynamically from the MySQL database and are not hard-coded.

The Flask backend uses SQLAlchemy queries in app/admin.py to retrieve the statistics. The user table is used to count registered job seekers, the job_advertisement table is used to count submitted job advertisements, and the fraud_analysis table is used to count the different fraud risk levels.

The retrieved values are returned by the Flask statistics API as a JSON response.

The data flow is:
MySQL Database
      ↓
SQLAlchemy Queries
      ↓
Flask Backend
      ↓
Statistics API
      ↓
JSON Response
      ↓
Administrator Dashboard

Database connection details
Host: localhost
Port: 3306
Database name: fake_job_detection
Username: root
Password: (whatever you put in your .env file)

Do not upload the .env file, database passwords, API keys, or other sensitive credentials to GitHub.


**Just copy everything inside the big box and paste it directly into `README.md`.**