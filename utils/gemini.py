import json
from google import genai
from config import Config

client = genai.Client(
    api_key=Config.GEMINI_API_KEY
    )

def generate_gemini_response(prompt):
    """
    Sends a prompt to Gemini and returns the raw text response.
    """

    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=prompt
    )

    return response.text

def create_question_prompt(
    resume_text,
    role,
    experience,
    difficulty,
    question_count
):
    return f"""
You are an experienced technical interviewer.
Generate exactly {question_count} interview questions for a candidate.
Candidate Details:
Job Role:
{role}
Experience Level:
{experience}
Difficulty Level:
{difficulty}
Resume:
{resume_text}
Instructions:
1. The questions must be based on the candidate's resume.
2. The questions must be relevant to the selected job role.
3. The questions must match the selected experience level.
4. The questions must follow the selected difficulty level.
5. Generate exactly {question_count} questions.
6. Arrange the questions in the following order:
   - First question: HR / Introduction
   - Middle questions: Technical questions based on the resume and role
   - Final question: Behavioural or situational question
7. Avoid repeating similar questions.
8. Make the interview feel realistic, as if conducted by an actual interviewer.
9. Do not ask questions about technologies or concepts that are not mentioned in the candidate's resume unless they are fundamental knowledge expected for the selected job role.
Return ONLY valid JSON.
Do NOT include:
- Markdown
- Triple backticks
- Explanations
- Headings
- Numbering
- Any text outside the JSON
Return exactly in this format:
{{
    "questions": [
        "Question 1",
        "Question 2",
        "Question 3"
    ]
}}
"""

def generate_interview_questions(
    resume_text,
    role,
    experience,
    difficulty,
    question_count
):
    try:
        prompt = create_question_prompt(
            resume_text,
            role,
            experience,
            difficulty,
            question_count
        )

        response_text = generate_gemini_response(prompt).strip()

        # Remove Markdown if Gemini returns it
        if response_text.startswith("```json"):
            response_text = response_text.replace("```json", "", 1)

        if response_text.endswith("```"):
            response_text = response_text[:-3]

        response_text = response_text.strip()

        data = json.loads(response_text)
        
        # Check if 'questions' key exists
        if "questions" not in data:
            raise ValueError(
                "Gemini response does not contain a 'questions' field."
            )
        
        questions = data["questions"]
        
        # Ensure 'questions' is a list
        if not isinstance(questions, list):
            raise ValueError(
                "'questions' should be a list."
            )
        
        # Ensure correct number of questions
        if len(questions) != question_count:
            raise ValueError(
                f"Expected {question_count} questions but received {len(questions)}."
            )
        
        return questions
        
    except Exception as e:
        raise RuntimeError(f"Failed to generate interview questions: {e}")
    
def create_evaluation_prompt(
    resume_text,
    role,
    experience,
    difficulty,
    questions,
    answers
):

    interview_text = ""
    for index, (question, answer) in enumerate(
        zip(questions, answers),
        start=1
    ):
        interview_text += f"""
Question {index}:
{question}
Answer {index}:
{answer}
"""
    return f"""
You are an experienced technical interviewer.
Evaluate the candidate's interview performance.
Candidate Details:
Job Role:
{role}
Experience Level:
{experience}
Difficulty Level:
{difficulty}
Resume:
{resume_text}
Interview Transcript:
{interview_text}
Evaluation Guidelines:
1. Evaluate the answers based on correctness, clarity, communication, and technical knowledge.
2. Consider the candidate's experience level while evaluating.
3. Consider the selected difficulty level.
4. Do not expect senior-level answers from a fresher.
5. Give constructive and realistic feedback.
6. Do not be overly harsh or overly generous.
7. Base your evaluation only on the interview answers and the resume.
8. Give an overall score as an integer between 0 and 100.
Return ONLY valid JSON.
Do NOT include:
- Markdown
- Triple backticks
- Explanations
- Headings
- Numbering
- Any text outside the JSON
Return exactly in this format:
{{
    "score": 85,
    "strengths": [
        "Strength 1",
        "Strength 2"
    ],
    "weaknesses": [
        "Weakness 1",
        "Weakness 2"
    ],
    "feedback": "Overall evaluation here."
}}
"""
def generate_interview_evaluation(
    resume_text,
    role,
    experience,
    difficulty,
    questions,
    answers
):
    try:

        prompt = create_evaluation_prompt(
            resume_text,
            role,
            experience,
            difficulty,
            questions,
            answers
        )
        response_text = generate_gemini_response(prompt)
        response_text = response_text.strip()

        # Remove Markdown if Gemini returns it
        if response_text.startswith("```json"):
            response_text = response_text.replace("```json", "", 1)
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        data = json.loads(response_text)
        required_fields = [
            "score",
            "strengths",
            "weaknesses",
            "feedback"
        ]
        
        for field in required_fields:
        
            if field not in data:
                raise ValueError(
                    f"Gemini response is missing '{field}'."
                )
        score = data["score"]

        if not isinstance(score, int):
            raise ValueError(
                "Score must be an integer."
            )
        
        if score < 0 or score > 100:
            raise ValueError(
                "Score must be between 0 and 100."
            )
        
        strengths = data["strengths"]

        if not isinstance(strengths, list):
            raise ValueError(
                "'strengths' must be a list."
            )
        for strength in strengths:
            if not isinstance(strength, str):
                raise ValueError(
                    "Every strength must be a string."
                )

        
        weaknesses = data["weaknesses"]

        if not isinstance(weaknesses, list):
            raise ValueError(
                "'weaknesses' must be a list."
            )
        for weakness in weaknesses:
            if not isinstance(weakness, str):
                raise ValueError(
                    "Every weakness must be a string."
                )
        
        feedback = data["feedback"]

        if not isinstance(feedback, str):
            raise ValueError(
                "'feedback' must be a string."
            )
        
        return data

    except Exception as e:
        raise RuntimeError(
            f"Failed to generate interview evaluation: {e}"
        )