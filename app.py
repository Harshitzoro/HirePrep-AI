import os
import uuid
from flask import (Flask, render_template, request, redirect, url_for, flash)
from werkzeug.utils import secure_filename
from config import Config
from flask import session
from utils.db import (get_db_connection, get_latest_ats_result,save_interview_result,get_interview_history,get_dashboard_statistics,
                      get_recent_interviews,get_user_profile,get_profile_summary,save_ats_result,get_total_users,
                      get_total_interviews,get_total_ats,get_average_interview_score,get_recent_users,get_recent_interviews_admin,)
from utils.auth import hash_password,verify_password
from utils.helpers import allowed_file
from utils.gemini import (generate_interview_questions,generate_interview_evaluation,generate_ats_analysis)
from utils.pdf_reader import extract_text_from_pdf
from io import BytesIO
from flask import send_file
from reportlab.platypus import (SimpleDocTemplate,Paragraph,Spacer)
from reportlab.lib.styles import getSampleStyleSheet
app = Flask(__name__)
app.config["SECRET_KEY"] = Config.SECRET_KEY

def generate_pdf_report(interview, evaluation, ats_result):
    buffer = BytesIO()
    document = SimpleDocTemplate(buffer)
    styles = getSampleStyleSheet()
    story = []
    story.append(
        Paragraph(
            "HirePrep AI - Interview Report",
            styles["Title"]
        )
    )
    story.append(Spacer(1, 20))
    story.append(
        Paragraph(
            f"<b>Candidate:</b> {interview['name']}",
            styles["BodyText"]
        )
    )
    story.append(
        Paragraph(
            f"<b>Job Role:</b> {interview['role']}",
            styles["BodyText"]
        )
    )
    story.append(
        Paragraph(
            f"<b>Overall Score:</b> {interview['overall_score']}%",
            styles["BodyText"]
        )
    )
    story.append(Spacer(1, 15))    
    story.append(
        Paragraph(
            "<b>Interview Details</b>",
            styles["Heading2"]
        )
    )    
    story.append(
        Paragraph(
            f"Experience: {interview['experience']}",
            styles["BodyText"]
        )
    )    
    story.append(
        Paragraph(
            f"Difficulty: {interview['difficulty']}",
            styles["BodyText"]
        )
    )    
    story.append(
        Paragraph(
            f"Interview Type: {interview['interview_type']}",
            styles["BodyText"]
        )
    )
    story.append(Spacer(1,15))    
    story.append(
        Paragraph(
            "<b>Skill-wise Evaluation</b>",
            styles["Heading2"]
        )
    )
    
    story.append(
        Paragraph(
            f"Technical: {evaluation['technical']}%",
            styles["BodyText"]
        )
    )   
    story.append(
        Paragraph(
            f"Communication: {evaluation['communication']}%",
            styles["BodyText"]
        )
    )    
    story.append(
        Paragraph(
            f"Problem Solving: {evaluation['problem_solving']}%",
            styles["BodyText"]
        )
    )   
    story.append(
        Paragraph(
            f"Confidence: {evaluation['confidence']}%",
            styles["BodyText"]
        )
    )
    story.append(Spacer(1,15))
    story.append(
        Paragraph(
            "<b>ATS Resume Analysis</b>",
            styles["Heading2"]
        )
    )
    story.append(
        Paragraph(
            f"ATS Score: {ats_result['ats_score']}%",
            styles["BodyText"]
        )
    )
    story.append(Spacer(1,10))
    story.append(
        Paragraph(
            "<b>Resume Summary</b>",
            styles["Heading3"]
        )
    ) 
    story.append(
        Paragraph(
            ats_result["resume_summary"],
            styles["BodyText"]
        )
    )
    story.append(Spacer(1,15))
    story.append(
        Paragraph(
            "<b>Strengths</b>",
            styles["Heading2"]
        )
    )
    for strength in evaluation["strengths"]:    
        story.append(
            Paragraph(
                f"• {strength}",
                styles["BodyText"]
            )
        )
    story.append(Spacer(1,15))
    story.append(
        Paragraph(
            "<b>Areas for Improvement</b>",
            styles["Heading2"]
        )
    )    
    for weakness in evaluation["weaknesses"]:
        story.append(
            Paragraph(
                f"• {weakness}",
                styles["BodyText"]
            )
        )
    story.append(Spacer(1,15))
    story.append(
        Paragraph(
            "<b>Overall Feedback</b>",
            styles["Heading2"]
        )
    )
    story.append(
        Paragraph(
            evaluation["feedback"],
            styles["BodyText"]
        )
    )
    story.append(Spacer(1,15))
    story.append(
        Paragraph(
            "<b>ATS Recommendations</b>",
            styles["Heading2"]
        )
    )
    for recommendation in ats_result["recommendations"].split("\n"):
        if recommendation.strip():
            story.append(
                Paragraph(
                    f"• {recommendation}",
                    styles["BodyText"]
                )
            )
    story.append(Spacer(1,25))
    story.append(
        Paragraph(
            "Generated by HirePrep AI",
            styles["Italic"]
        )
    )
    document.build(story)
    buffer.seek(0)
    return buffer

@app.route("/")
def index():

    connection = get_db_connection()

    if connection:
        connection.close()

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

        if user["email"] == "admin@hireprep.ai":       
            session["is_admin"] = True 
        else:        
            session["is_admin"] = False
        print("Logged in email:", user["email"])
        print("is_admin =", session["is_admin"])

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


        recent_interviews = get_recent_interviews(
            session["user_id"]
        )
        last_5_scores = []
        improvement = 0

        for interview in recent_interviews[:5]:
            last_5_scores.append(interview["score"])
        
        if len(last_5_scores) >= 2:
            improvement = last_5_scores[0] - last_5_scores[1]

        latest_score = 0
        latest_evaluation = None

        
        if recent_interviews:
            latest_score = recent_interviews[0]["score"]
        if "interview" in session and "evaluation" in session["interview"]:
            latest_evaluation = session["interview"]["evaluation"]
        
        return render_template(
            "dashboard.html",
            statistics=statistics,
            recent_interviews=recent_interviews,
            latest_score=latest_score,
            latest_evaluation=latest_evaluation,
            last_5_scores=last_5_scores,
            improvement=improvement
        )

    except Exception as e:

        flash(f"Unable to load dashboard: {e}")

        return redirect(url_for("login"))
    
@app.route("/admin")
def admin():
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if not session.get("is_admin", False):
        flash("Access denied. Admins only.")
        return redirect(url_for("dashboard"))
    total_users = get_total_users()
    total_interviews = get_total_interviews()
    total_ats = get_total_ats()
    average_score = get_average_interview_score()
    recent_users = get_recent_users()
    recent_interviews = get_recent_interviews_admin()
    return render_template(
        "admin.html",
        total_users=total_users,
        total_interviews=total_interviews,
        total_ats=total_ats,
        average_score=average_score,
        recent_users=recent_users,
        recent_interviews=recent_interviews
    )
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
    interview_type = request.form["interview_type"]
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

    # Extract text from uploaded resume
    resume_text = extract_text_from_pdf(file_path)
    ats_result = generate_ats_analysis(
            resume_text=resume_text,
            role=role
        )
    session["resume_text"] = resume_text
    save_ats_result(
        user_id=session["user_id"],
        job_role=role,
        ats_score=ats_result["ats_score"],
        summary=ats_result["summary"],
        strengths="\n".join(ats_result["strengths"]),
        missing_keywords="\n".join(ats_result["missing_keywords"]),
        recommendations="\n".join(ats_result["recommendations"])
    )
          # Generate AI interview questions
    questions = generate_interview_questions(
        resume_text=resume_text,
        role=role,
        experience=experience,
        difficulty=difficulty,
        interview_type=interview_type,
        question_count=question_count
    )
    # Save interview configuration in session
    session["interview"] = {
        "role": role,
        "experience": experience,
        "difficulty": difficulty,
        "interview_type": interview_type,
        "question_count": question_count,
        "questions": questions,
        "current_question": 0,
        "answers": []
    }
    
    session.modified = True

    flash("Interview setup completed successfully.")
    
    return render_template(
        "ats_result.html",
        ats=ats_result
    )
    
@app.route("/ats")
def ats():

    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))

    if "ats_result" not in session:
        flash("Please analyze a resume first.")
        return redirect(url_for("setup"))

    return render_template(
        "ats_result.html",
        ats=session["ats_result"]
    )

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
    
        session["interview"]["current_question"] += 1

        session.modified = True

        if session["interview"]["current_question"] >= len(session["interview"]["questions"]):
           evaluation = generate_interview_evaluation(
               resume_text=session["resume_text"],
               role=session["interview"]["role"],
               experience=session["interview"]["experience"],
               difficulty=session["interview"]["difficulty"],
               questions=session["interview"]["questions"],
               answers=[
                   item["answer"]
                   for item in session["interview"]["answers"]
               ]
           )
       
           save_interview_result(
               user_id=session["user_id"],
               role=session["interview"]["role"],
               experience=session["interview"]["experience"],
               score=evaluation["overall_score"],
               feedback=evaluation["feedback"]
           )
       
           session["interview"]["evaluation"] = evaluation
       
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

    # Check FIRST
    if "evaluation" not in session["interview"]:
        flash("Interview evaluation not found. Please complete a new interview.")
        return redirect(url_for("setup"))

    interview_summary = {
        "name": session["name"],
        "role": session["interview"]["role"],
        "experience": session["interview"]["experience"],
        "difficulty": session["interview"]["difficulty"],
        "question_count": session["interview"]["question_count"],
        "answers": session["interview"]["answers"],
        "overall_score": session["interview"]["evaluation"]["overall_score"]
    }

    evaluation = session["interview"]["evaluation"]

    return render_template(
        "result.html",
        interview=interview_summary,
        evaluation=evaluation
    )

@app.route("/download-report")
def download_report():
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    if "interview" not in session:
        flash("No interview found.")
        return redirect(url_for("dashboard"))
    if "evaluation" not in session["interview"]:
        flash("Interview evaluation not found.")
        return redirect(url_for("dashboard"))
    ats_result = get_latest_ats_result(session["user_id"])
    if ats_result is None:
        flash("ATS report not found.")
        return redirect(url_for("dashboard"))
    interview = {
        "name": session["name"],
        "role": session["interview"]["role"],
        "experience": session["interview"]["experience"],
        "difficulty": session["interview"]["difficulty"],
        "interview_type": session["interview"]["interview_type"],
        "overall_score": session["interview"]["evaluation"]["overall_score"]
    }
    pdf = generate_pdf_report(
        interview,
        session["interview"]["evaluation"],
        ats_result
    )
    return send_file(
        pdf,
        as_attachment=True,
        download_name="HirePrep_AI_Report.pdf",
        mimetype="application/pdf"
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