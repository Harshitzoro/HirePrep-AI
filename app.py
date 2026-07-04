import os
import uuid
from flask import (Flask, render_template, request, redirect, url_for, flash)
from werkzeug.utils import secure_filename
from config import Config
from flask import session
from utils.db import get_db_connection
from utils.auth import hash_password,verify_password
from utils.helpers import allowed_file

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

    return render_template("dashboard.html")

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
    questions = request.form["questions"]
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

    # Temporary testing
    print("Role:", role)
    print("Experience:", experience)
    print("Difficulty:", difficulty)
    print("Questions:", questions)
    print("Uploaded File:", resume.filename)
    flash("Interview setup completed successfully.")

    return redirect(url_for("interview"))

    
@app.route("/interview")
def interview():

    # User must be logged in
    if "user_id" not in session:
        flash("Please login first.")
        return redirect(url_for("login"))
    return render_template("interview.html")
    
   
if __name__ == "__main__":
    app.run(debug=True)