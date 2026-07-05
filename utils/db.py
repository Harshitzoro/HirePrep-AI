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