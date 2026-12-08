from flask import Flask, render_template, request
from pathlib import Path
import oracledb
from dotenv import load_dotenv
import os


BASE_DIR = Path(__file__).resolve().parent.parent

app = Flask(__name__, template_folder=str(BASE_DIR / "Frontend" / "templates"), static_folder=str(BASE_DIR/"Frontend"/"static"))


    
load_dotenv(BASE_DIR/"sql"/"database.env")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_SERVICE = os.getenv("DB_SERVICE")

def get_connection():
    connection = oracledb.connect(
        user= DB_USER,
        password=DB_PASSWORD,
        dsn=f"{DB_HOST}:{DB_PORT}/{DB_SERVICE}"
    )
    return connection

@app.route("/")
def home():
    return render_template("menu.html")

@app.route("/employee")
def employee():
    return render_template("employeemenu.html")

@app.route("/jobs", methods=["GET", "POST"])
def job():
    job_title = None
    searched = False

    if request.method == "POST":
        searched = True
        job_id = request.form.get("job_id")

        connection = get_connection()
        cursor = connection.cursor()

        try:
            cursor.execute(
                "SELECT JOB_TITLE FROM HR_JOBS WHERE JOB_ID = :job_id",
                {"job_id": job_id}
            )

            result = cursor.fetchone()

            if result:
                job_title = result[0]

        finally:
            cursor.close()
            connection.close()

    return render_template(
        "jobmenu.html",
        job_title=job_title,
        
        searched=searched
    )

@app.route("/departments")
def department():
    return render_template("departmentmenu.html")


@app.route("/identify-job", methods=["GET", "POST"])
def identify_job():
    job_title = None
    job_id = None
    min_salary = None
    max_salary = None
    searched = False

    if request.method == "POST":
        searched = True
        job_id = request.form.get("job_id")

        connection = get_connection()
        cursor = connection.cursor()

        try:
            cursor.execute(
                """SELECT JOB_TITLE, JOB_ID, MIN_SALARY, MAX_SALARY
                   FROM HR_JOBS
                   WHERE JOB_ID = :job_id""",
                {"job_id": job_id}
            )

            result = cursor.fetchone()

            if result:
                job_title = result[0]
                job_id = result[1]
                min_salary = result[2]
                max_salary = result[3]

        finally:
            cursor.close()
            connection.close()

    return render_template(
        "jobmenu.html",
        job_title=job_title,
        job_id=job_id,
        min_salary=min_salary,
        max_salary=max_salary,
        searched=searched
    )

@app.route("/update-job", methods=["POST"])
def update_job():
    job_id = request.form.get("job_id")
    job_title = request.form.get("job_title")
    min_salary = request.form.get("min_salary")
    max_salary = request.form.get("max_salary")

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """UPDATE HR_JOBS
               SET JOB_TITLE = :job_title,
                   MIN_SALARY = :min_salary,
                   MAX_SALARY = :max_salary
               WHERE JOB_ID = :job_id""",
            {
                "job_title": job_title,
                "min_salary": min_salary,
                "max_salary": max_salary,
                "job_id": job_id
            }
        )

        connection.commit()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "actionsuccess.html", message="Job information successfuly updated!"
    )

if __name__ == "__main__":
    app.run(debug=True)