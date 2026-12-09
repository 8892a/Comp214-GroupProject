from datetime import datetime, date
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

@app.route("/employee/hire", methods=["GET", "POST"])
def hire_employee():
    message = None
    error = None

    connection = get_connection()
    cursor = connection.cursor()
    try:
        if request.method == "POST":
            f = request.form
            try:
                hire_date = datetime.strptime(f["hire_date"], "%Y-%m-%d")
                manager_id = int(f["manager_id"]) if f["manager_id"] else None
                # Same order as the procedure's 9 parameters:
                cursor.callproc("employee_hire_sp", [
                    f["first_name"], f["last_name"], f["email"],
                    float(f["salary"]), hire_date, f["phone"],
                    f["job_id"], manager_id, int(f["department_id"])
                ])
                message = "Employee hired successfully!"
            except (ValueError, oracledb.DatabaseError) as e:
                connection.rollback()
                # Show only the first line, e.g. "ORA-20001: Salary out of range"
                error = str(e).split("\n")[0]

        # These fill the three dropdown boxes:
        cursor.execute("SELECT JOB_ID, JOB_TITLE FROM HR_JOBS ORDER BY JOB_ID")
        jobs = cursor.fetchall()
        cursor.execute("SELECT EMPLOYEE_ID, FIRST_NAME, LAST_NAME FROM HR_EMPLOYEES ORDER BY LAST_NAME")
        managers = cursor.fetchall()
        cursor.execute("SELECT DEPARTMENT_ID, DEPARTMENT_NAME FROM HR_DEPARTMENTS ORDER BY DEPARTMENT_ID")
        departments = cursor.fetchall()

        # Newest employees, shown at the bottom (the assignment asks for this)
        cursor.execute("""SELECT EMPLOYEE_ID, FIRST_NAME, LAST_NAME, EMAIL, JOB_ID, SALARY, DEPARTMENT_ID
                          FROM HR_EMPLOYEES ORDER BY EMPLOYEE_ID DESC FETCH FIRST 5 ROWS ONLY""")
        recent = cursor.fetchall()
    finally:
        cursor.close()
        connection.close()

    return render_template("hire_employee.html", jobs=jobs, managers=managers,
                           departments=departments, recent=recent, message=message,
                           error=error, today=date.today().isoformat(), form=request.form)


@app.route("/departments", methods=["GET"])
def department():
    department_list = []
    selected_id = request.args.get("department_id")
    selected_department = None

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """SELECT DEPARTMENT_ID, DEPARTMENT_NAME FROM HR_DEPARTMENTS ORDER BY DEPARTMENT_ID"""
        )
        department_list = cursor.fetchall()

        if selected_id:
            cursor.execute(
                """SELECT DEPARTMENT_ID, DEPARTMENT_NAME, MANAGER_ID, LOCATION_ID FROM HR_DEPARTMENTS WHERE DEPARTMENT_ID = :department_id""",
                {"department_id": selected_id}
            )
            selected_department = cursor.fetchone()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "departmentmenu.html",
        department_list=department_list,
        selected_id=selected_id,
        selected_department=selected_department
    )


@app.route("/jobs/new", methods=["GET", "POST"])
def create_job():
    message = None
    error = None

    if request.method == "POST":
        f = request.form
        connection = get_connection()
        cursor = connection.cursor()
        try:
            cursor.callproc("new_job", [
                f["job_id"].strip().upper(), f["job_title"],
                int(f["min_salary"]), int(f["max_salary"])
            ])
            message = "A new job has been created"
        except (ValueError, oracledb.DatabaseError) as e:
            error = str(e).split("\n")[0]
        finally:
            cursor.close()
            connection.close()

    return render_template("jobcreate.html", message=message, error=error, form=request.form)


if __name__ == "__main__":
    app.run(debug=True)



# @app.route("/employee/hire", methods=["GET", "POST"])
# def hire_employee():
#     message = None
#     error = None

#     connection = get_connection()
#     cursor = connection.cursor()
#     try:
#         if request.method == "POST":
#             f = request.form
#             try:
#                 hire_date = datetime.strptime(f["hire_date"], "%Y-%m-%d")
#                 manager_id = int(f["manager_id"]) if f["manager_id"] else None
#                 # Same order as the procedure's 9 parameters:
#                 cursor.callproc("employee_hire_sp", [
#                     f["first_name"], f["last_name"], f["email"],
#                     float(f["salary"]), hire_date, f["phone"],
#                     f["job_id"], manager_id, int(f["department_id"])
#                 ])
#                 message = "Employee hired successfully!"
#             except (ValueError, oracledb.DatabaseError) as e:
#                 connection.rollback()
#                 # Show only the first line, e.g. "ORA-20001: Salary out of range"
#                 error = str(e).split("\n")[0]

#         # These fill the three dropdown boxes:
#         cursor.execute("SELECT JOB_ID, JOB_TITLE FROM HR_JOBS ORDER BY JOB_ID")
#         jobs = cursor.fetchall()
#         cursor.execute("SELECT EMPLOYEE_ID, FIRST_NAME, LAST_NAME FROM HR_EMPLOYEES ORDER BY LAST_NAME")
#         managers = cursor.fetchall()
#         cursor.execute("SELECT DEPARTMENT_ID, DEPARTMENT_NAME FROM HR_DEPARTMENTS ORDER BY DEPARTMENT_ID")
#         departments = cursor.fetchall()

#         # Newest employees, shown at the bottom (the assignment asks for this)
#         cursor.execute("""SELECT EMPLOYEE_ID, FIRST_NAME, LAST_NAME, EMAIL, JOB_ID, SALARY, DEPARTMENT_ID
#                           FROM HR_EMPLOYEES ORDER BY EMPLOYEE_ID DESC FETCH FIRST 5 ROWS ONLY""")
#         recent = cursor.fetchall()
#     finally:
#         cursor.close()
#         connection.close()

#     return render_template("hire_employee.html", jobs=jobs, managers=managers,
#                            departments=departments, recent=recent, message=message,
#                            error=error, today=date.today().isoformat(), form=request.form)    

# @app.route("/departments", methods=["GET"])
# def department():
#     department_list = []
#     selected_id= request.args.get("department_id")
#     selected_department = None

#     connection = get_connection()
#     cursor = connection.cursor()

#     try:
#         cursor.execute(
#             """SELECT DEPARTMENT_ID, DEPARTMENT_NAME FROM HR_DEPARTMENTS ORDER BY DEPARTMENT_ID"""
#         )
#         department_list = cursor.fetchall()

#         if selected_id:
#             cursor.execute(
#                 """SELECT DEPARTMENT_ID, DEPARTMENT_NAME, MANAGER_ID, LOCATION_ID FROM HR_DEPARTMENTS WHERE DEPARTMENT_ID = :department_id""",
#                 {"department_id" : selected_id}
#             )
#             selected_department = cursor.fetchone()

#     finally:
#         cursor.close()
#         connection.close()

#     return render_template("hire_employee.html", jobs=jobs, managers=managers,
#                            departments=departments, recent=recent, message=message,
#                            error=error, today=date.today().isoformat(), form=request.form)


# @app.route("/jobs/new", methods=["GET", "POST"])
# def create_job():
#     message = None
#     error = None

#     if request.method == "POST":
#         f = request.form
#         connection = get_connection()
#         cursor = connection.cursor()
#         try:
#             cursor.callproc("new_job", [
#                 f["job_id"].strip().upper(), f["job_title"],
#                 int(f["min_salary"]), int(f["max_salary"])
#             ])
#             message = "A new job has been created"
#         except (ValueError, oracledb.DatabaseError) as e:
#             error = str(e).split("\n")[0]
#         finally:
#             cursor.close()
#             connection.close()

#     return render_template("jobcreate.html", message=message, error=error, form=request.form)
#     return render_template(
#         "departmentmenu.html",
#         department_list=department_list,
#         selected_id=selected_id,
#         selected_department=selected_department
#     )

# if __name__ == "__main__":
#     app.run(debug=True)