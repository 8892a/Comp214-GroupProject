from flask import Flask, render_template
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

app = Flask(__name__, template_folder=str(BASE_DIR / "Frontend" / "templates"), static_folder=str(BASE_DIR/"Frontend"/"static"))

@app.route("/")
def home():
    return render_template("menu.html")

@app.route("/employee")
def employee():
    return render_template("employeemenu.html")

@app.route("/jobs")
def job():
    return render_template("jobmenu.html")

@app.route("/departments")
def department():
    return render_template("departmentmenu.html")

if __name__ == "__main__":
    app.run(debug=True)