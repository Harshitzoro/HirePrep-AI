import mysql.connector
from config import Config


def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host=Config.DB_HOST,
            port=Config.DB_PORT,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            database=Config.DB_NAME
        )

        return connection

    except mysql.connector.Error as err:
        print(f"Database Error: {err}")
        return None
    
def save_interview_result(
    user_id,
    role,
    experience,
    score,
    feedback
):
    connection = get_db_connection()

    if connection is None:
        raise RuntimeError("Database connection failed.")

    cursor = connection.cursor()

    query = """
    INSERT INTO interviews
    (
        user_id,
        interview_role,
        interview_level,
        score,
        feedback
    )
    VALUES
    (
        %s,
        %s,
        %s,
        %s,
        %s
    )
    """

    cursor.execute(
        query,
        (
            user_id,
            role,
            experience,
            score,
            feedback
        )
    )

    connection.commit()

    cursor.close()

    connection.close()

def get_interview_history(user_id):
    """
    Fetch all interviews of a user ordered by newest first.
    """

    connection = get_db_connection()

    if connection is None:
        raise RuntimeError("Database connection failed.")

    cursor = connection.cursor(dictionary=True)

    query = """
    SELECT
        interview_id,
        interview_role,
        interview_level,
        score,
        feedback,
        DATE_FORMAT(interview_date, '%d %b %Y %h:%i %p') AS interview_date
    FROM interviews
    WHERE user_id = %s
    ORDER BY interview_date DESC
    """

    cursor.execute(query, (user_id,))

    interviews = cursor.fetchall()

    cursor.close()
    connection.close()

    return interviews

def get_dashboard_statistics(user_id):
    """
    Fetch interview statistics for the dashboard.
    """

    connection = get_db_connection()

    if connection is None:
        raise RuntimeError("Database connection failed.")

    cursor = connection.cursor(dictionary=True)

    query = """
    SELECT
        COUNT(*) AS total_interviews,
        ROUND(AVG(score), 0) AS average_score,
        MAX(score) AS best_score
    FROM interviews
    WHERE user_id = %s
    """

    cursor.execute(query, (user_id,))

    statistics = cursor.fetchone()
    statistics["average_score"] = statistics["average_score"] or 0
    statistics["best_score"] = statistics["best_score"] or 0

    cursor.close()
    connection.close()

    return statistics

def get_recent_interviews(user_id, limit=3):
    """
    Fetch the most recent interviews for the dashboard.
    """

    connection = get_db_connection()

    if connection is None:
        raise RuntimeError("Database connection failed.")

    cursor = connection.cursor(dictionary=True)

    query = """
    SELECT
        interview_role,
        interview_level,
        score,
        DATE_FORMAT(interview_date, '%d %b %Y %h:%i %p') AS interview_date
    FROM interviews
    WHERE user_id = %s
    ORDER BY interview_date DESC
    LIMIT %s
    """

    cursor.execute(query, (user_id, limit))

    recent_interviews = cursor.fetchall()

    cursor.close()
    connection.close()

    return recent_interviews

def get_user_profile(user_id):
    """
    Fetch profile information of the logged-in user.
    """

    connection = get_db_connection()

    if connection is None:
        raise RuntimeError("Database connection failed.")

    cursor = connection.cursor(dictionary=True)

    query = """
    SELECT
        full_name,
        email,
        DATE_FORMAT(created_at, '%d %b %Y') AS member_since
    FROM users
    WHERE user_id = %s
    """

    cursor.execute(query, (user_id,))

    profile = cursor.fetchone()

    cursor.close()
    connection.close()

    return profile

def get_profile_summary(user_id):
    """
    Fetch profile information along with interview statistics.
    """

    profile = get_user_profile(user_id)

    statistics = get_dashboard_statistics(user_id)

    return {
        "profile": profile,
        "statistics": statistics
    }
def save_ats_result(
    user_id,
    job_role,
    ats_score,
    summary,
    strengths,
    missing_keywords,
    recommendations
):
    connection = get_db_connection()
    cursor = connection.cursor()
    query = """
    INSERT INTO resume_analysis
    (
        user_id,
        job_role,
        ats_score,
        resume_summary,
        strengths,
        missing_keywords,
        recommendations
    )
    VALUES
    (%s, %s, %s, %s, %s, %s, %s)
    """
    cursor.execute(
        query,
        (
            user_id,
            job_role,
            ats_score,
            summary,
            strengths,
            missing_keywords,
            recommendations
        )
    )
    connection.commit()
    cursor.close()
    connection.close()

def get_total_users():

    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT COUNT(*) AS total FROM users"
    )

    result = cursor.fetchone()

    cursor.close()
    connection.close()

    return result["total"]

def get_total_interviews():

    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT COUNT(*) AS total FROM interviews"
    )

    result = cursor.fetchone()

    cursor.close()
    connection.close()

    return result["total"]

def get_total_ats():

    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT COUNT(*) AS total FROM resume_analysis"
    )

    result = cursor.fetchone()

    cursor.close()
    connection.close()

    return result["total"]

def get_average_interview_score():

    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
        ROUND(AVG(score),2) AS average_score
        FROM interviews
        """
    )

    result = cursor.fetchone()

    cursor.close()
    connection.close()

    return result["average_score"] or 0

def get_recent_users():

    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            full_name,
            email
        FROM users
        ORDER BY user_id DESC
        LIMIT 5
        """
    )

    result = cursor.fetchall()

    cursor.close()
    connection.close()

    return result
def get_recent_interviews_admin():

    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            interview_role,
            interview_level,
            score,
            interview_date
        FROM interviews
        ORDER BY interview_date DESC
        LIMIT 5
        """
    )

    result = cursor.fetchall()

    cursor.close()
    connection.close()

    return result

def get_latest_ats_result(user_id):

    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            ats_score,
            resume_summary,
            strengths,
            missing_keywords,
            recommendations
        FROM resume_analysis
        WHERE user_id = %s
        ORDER BY analysis_id DESC
        LIMIT 1
        """,
        (user_id,)
    )

    result = cursor.fetchone()

    cursor.close()
    connection.close()

    return result