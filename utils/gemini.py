import json
from google import genai
from config import Config

client = genai.Client(
    api_key=Config.GEMINI_API_KEY
    )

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

        response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=prompt
        )

        response_text = response.text.strip()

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