import os
import uuid
from flask import (Flask, render_template, request, redirect, url_for, flash)
from werkzeug.utils import secure_filename
from config import Config
from flask import session
from utils.db import (get_db_connection,save_interview_result,get_interview_history,get_dashboard_statistics,
                      get_recent_interviews,get_user_profile,get_profile_summary)
from utils.auth import hash_password,verify_password
from utils.helpers import allowed_file
from utils.gemini import (generate_interview_questions,generate_interview_evaluation)
from utils.pdf_reader import extract_text_from_pdf

app = Flask(__name__)
app.config["SECRET_KEY"] = Config.SECRET_KEY

@app.route("/")
def index():

    connection = get_db_connection()

    if connection:
        print("Database Connected Successfully!")
        connection.close()
    else:
        print("Database Connection Failed!")

    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():

    # Display login page
    if request.method == "GET":
        return render_template("login.html")

    # ----------------------------
    # POST Request Starts Here
    # ----------------------------

    email = request.form["email"]
    password = request.form["password"]

    # Connect to database
    connection = get_db_connection()

    if connection is None:
        flash("Database connection failed.")
        return redirect(url_for("login"))

    cursor = connection.cursor(dictionary=True)

    # Find user by email
    query = "SELECT * FROM users WHERE email = %s"
    cursor.execute(query, (email,))
    user = cursor.fetchone()

    cursor.close()
    connection.close()

    # Check if user exists and password is correct
    if user and verify_password(user["password_hash"], password):

        # Store user information in session
        session["user_id"] = user["user_id"]
        session["name"] = user["full_name"]

        flash("Login successful!")

        return redirect(url_for("dashboard"))

    # Login failed
    flash("Invalid email or password.")

    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():

    # If the user simply opens the page
    if request.method == "GET":
        return render_template("register.html")

    # ----------------------------
    # POST Request Starts Here
    # ----------------------------

    # Read form data
    name = request.form["name"]
    email = request.form["email"]
    password = request.form["password"]
    confirm_password = request.form["confirm_password"]

    # Check if passwords match
    if password != confirm_password:
        flash("Passwords do not match.")
        return redirect(url_for("register"))

    # Connect to database
    connection = get_db_connection()

    if connection is None:
        flash("Database connection failed.")
        return redirect(url_for("register"))

    cursor = connection.cursor(dictionary=True)

    # Check if email already exists
    query = "SELECT * FROM users WHERE email = %s"
    cursor.execute(query, (email,))
    existing_user = cursor.fetchone()

    if existing_user:
        cursor.close()
        connection.close()

        flash("Email already registered.")
        return redirect(url_for("register"))

    # Hash password
    hashed_password = hash_password(password)

    # Insert new user
    insert_query = """
        INSERT INTO users (full_name, email, password_hash)
        VALUES (%s, %s, %s)
    """

    cursor.execute(
        insert_query,
        (name, email, hashed_password)
    )

    # Save changes
    connection.commit()

    # Close database
    cursor.close()
    connection.close()

    flash("Registration successful. Please login.")

    return redirect(url_for("login"))

@app.route("/dashboard")
def dashboard():

    # User must be logged in
    if "user_id" not in session:

        flash("Please login first.")

        return redirect(url_for("login"))

    try:

        statistics = get_dashboard_statistics(
            session["user_id"]
        )

        interviews = get_interview_history(
            session["user_id"]
        )

        recent_interviews = get_recent_interviews(
            session["user_id"]
        )

        return render_template(
            "dashboard.html",
            statistics=statistics,
            recent_interviews=recent_interviews
        )

    except Exception as e:

        flash(f"Unable to load dashboard: {e}")

        return redirect(url_for("login"))
    

@app.route("/logout")
def logout():

    session.clear()

    flash("Logged out successfully.")

    return redirect(url_for("login"))

@app.route("/setup", methods=["GET", "POST"])
def setup():

    if "user_id" not in session:

        flash("Please login first.")

        return redirect(url_for("login"))

    if request.method == "GET":

        return render_template("setup.html")

        # Read text fields
    role = request.form["role"]
    experience = request.form["experience"]
    difficulty = request.form["difficulty"]
    question_count = int(request.form["questions"])
 # Read uploaded PDF
    resume = request.files["resume"]
    # Check if user selected a file
    if resume.filename == "":
        flash("Please select a PDF resume.")
        return redirect(url_for("setup"))
    # Validate file extension
    if not allowed_file(resume.filename):
        flash("Only PDF files are allowed.")
        return redirect(url_for("setup"))
    filename = f"{uuid.uuid4()}_{secure_filename(resume.filename)}"
    upload_folder = os.path.join("static", "uploads")
    file_path = os.path.join(upload_folder, filename)

    # Save PDF
    resume.save(file_path)

    print("Resume saved successfully.")
    print("Saved at:", file_path)

    # Extract text from uploaded resume
    resume_text = extract_text_from_pdf(file_path)
    # Generate AI interview questions
    questions = generate_interview_questions(
        resume_text=resume_text,
        role=role,
        experience=experience,
        difficulty=difficulty,
        question_count=question_count
    )
    
    # Save interview configuration in session
    session["interview"] = {
        "role": role,
        "experience": experience,
        "difficulty": difficulty,
        "question_count": question_count,
        "resume_text": resume_text,
        "questions": questions,
        "current_question": 0,
        "answers": []
    }
    
    session.modified = True

    flash("Interview setup completed successfully.")
    # print("\n===== Interview Session =====")
    # print(session["interview"]["questions"])
    # print(session["interview"]["current_question"])
    # print(session["interview"]["answers"])
    # print("=============================\n")
    
    return redirect(url_for("interview"))
    
@app.route("/interview", methods=["GET", "POST"])
def interview():

    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))

    if "interview" not in session:
        flash("Please start an interview first.")
        return redirect(url_for("setup"))

    # ----------------------------
    # Read submitted answer
    # ----------------------------
    
    if request.method == "POST":
    
        answer = request.form["answer"]
    
        # Get current question
        current_index = session["interview"]["current_question"]
        current_question = session["interview"]["questions"][current_index]
    
        # Store answer
        session["interview"]["answers"].append({
            "question": current_question,
            "answer": answer
        })
    
        # print("\n===== STORED ANSWERS =====")
    
        # for item in session["interview"]["answers"]:
        #     print(item)
    
        # print("==========================\n")

        session["interview"]["current_question"] += 1

        session.modified = True

        if session["interview"]["current_question"] >= len(session["interview"]["questions"]):
           evaluation = generate_interview_evaluation(
               resume_text=session["interview"]["resume_text"],
               role=session["interview"]["role"],
               experience=session["interview"]["experience"],
               difficulty=session["interview"]["difficulty"],
               questions=session["interview"]["questions"],
               answers=[
                   item["answer"]
                   for item in session["interview"]["answers"]
               ]
           )
        #    print("Evaluation received:")
        #    print(evaluation)
       
           save_interview_result(
               user_id=session["user_id"],
               role=session["interview"]["role"],
               experience=session["interview"]["experience"],
               score=evaluation["score"],
               feedback=evaluation["feedback"]
           )
       
           session["interview"]["evaluation"] = evaluation
           #    print("Session keys:")
           #    print(session["interview"].keys())
       
           session.modified = True
       
           flash("Interview completed successfully!")
       
           return redirect(url_for("result"))
        return redirect(url_for("interview"))
    

    current_index = session["interview"]["current_question"]

    questions = session["interview"]["questions"]

    current_question = questions[current_index]

    total_questions = len(questions)

    return render_template(
        "interview.html",
        question=current_question,
        question_number=current_index + 1,
        total_questions=total_questions
    )
    
@app.route("/result")
def result():
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if "interview" not in session:
        flash("No interview found.")
        return redirect(url_for("dashboard"))
    interview_summary = {
        "name": session["name"],
        "role": session["interview"]["role"],
        "experience": session["interview"]["experience"],
        "difficulty": session["interview"]["difficulty"],
        "question_count": session["interview"]["question_count"],
        "answers": session["interview"]["answers"]
    }
    evaluation = session["interview"]["evaluation"]
    if "evaluation" not in session["interview"]:
        flash("Interview evaluation not found. Please complete a new interview.")
        return redirect(url_for("setup"))
    return render_template(
        "result.html",
        interview=interview_summary,
        evaluation=evaluation
    )

@app.route("/new_interview")
def new_interview():

    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    session.pop("interview", None)
    flash("Start a new interview.")
    # print(session["interview"])
    return redirect(url_for("setup"))

@app.route("/history")
def history():

    # User must be logged in
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))

    try:
        interviews = get_interview_history(session["user_id"])
        if not interviews:
            flash("You haven't completed any interviews yet.")

        return render_template(
            "history.html",
            interviews=interviews
        )

    except Exception as e:
        flash(f"Unable to load interview history: {e}")
        return redirect(url_for("dashboard"))
    
@app.route("/profile")
def profile():

    # User must be logged in
    if "user_id" not in session:

        flash("Please login first.")

        return redirect(url_for("login"))

    try:

        summary = get_profile_summary(
            session["user_id"]
        )

        return render_template(
            "profile.html",
            profile=summary["profile"],
            statistics=summary["statistics"]
        )

    except Exception as e:

        flash(f"Unable to load profile: {e}")

        return redirect(url_for("dashboard"))

if __name__ == "__main__":
    app.run(debug=True)