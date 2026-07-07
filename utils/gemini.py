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
    interview_type,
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
Interview Type:
{interview_type}
Resume:
{resume_text}
Instructions:
1. The questions must be based on the candidate's resume.
2. The questions must be relevant to the selected job role.
3. The questions must match the selected experience level.
4. The questions must follow the selected difficulty level.
5. Generate exactly {question_count} questions.
6. Generate questions according to the selected Interview Type:

   If Interview Type is "Technical":
   - Generate only technical questions related to the candidate's resume and selected job role.

   If Interview Type is "HR":
   - Generate only HR, behavioral, situational and personality-based questions.

   If Interview Type is "Mixed":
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
def create_ats_prompt(
    resume_text,
    role
):
    return f"""
You are an experienced ATS (Applicant Tracking System) used by top companies.

Analyze the candidate's resume for the following job role:

Job Role:
{role}

Resume:

{resume_text}

Evaluate the resume based on:

- Relevance to the selected job role
- Skills
- Technical keywords
- Projects
- Experience
- Resume quality
- Overall ATS compatibility

Return ONLY valid JSON.

Do not include markdown.

Do not include explanations.

Return exactly this format:

{{
    "ats_score": 85,
    "summary": "Short ATS summary.",
    "strengths": [
        "Strength 1",
        "Strength 2",
        "Strength 3"
    ],
    "missing_keywords": [
        "Keyword 1",
        "Keyword 2",
        "Keyword 3"
    ],
    "recommendations": [
        "Recommendation 1",
        "Recommendation 2",
        "Recommendation 3"
    ]
}}
"""
def generate_ats_analysis(
    resume_text,
    role
):
    try:

        prompt = create_ats_prompt(
            resume_text,
            role
        )

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        response_text = response.text.strip()

        if response_text.startswith("```json"):
            response_text = response_text.replace("```json", "", 1)

        if response_text.endswith("```"):
            response_text = response_text[:-3]

        response_text = response_text.strip()

        data = json.loads(response_text)

        required_keys = [
            "ats_score",
            "summary",
            "strengths",
            "missing_keywords",
            "recommendations"
        ]

        for key in required_keys:
            if key not in data:
                raise ValueError(f"Missing field: {key}")

        return data

    except Exception as e:
        raise RuntimeError(
            f"Failed to generate ATS analysis: {e}"
        )
    

def generate_interview_questions(
    resume_text,
    role,
    experience,
    difficulty,
    interview_type,
    question_count
):
    try:
        prompt = create_question_prompt(
            resume_text,
            role,
            experience,
            difficulty,
            interview_type,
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

Evaluate the candidate based on:
1. Technical Knowledge (0-100)
2. Communication Skills (0-100)
3. Problem Solving Ability (0-100)
4. Confidence (0-100)
Then calculate an Overall Score (0-100).
Also provide:
- Three strengths
- Three weaknesses
- One overall feedback paragraph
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
    "overall_score": 85,
    "technical": 88,
    "communication": 80,
    "problem_solving": 84,
    "confidence": 82,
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
            "overall_score",
            "technical",
            "communication",
            "problem_solving",
            "confidence",
            "strengths",
            "weaknesses",
            "feedback"
        ]
        
        for field in required_fields:
        
            if field not in data:
                raise ValueError(
                    f"Gemini response is missing '{field}'."
                )
        overall_score = data["overall_score"]

        if not isinstance(overall_score, int):
            raise ValueError(
                "Overall score must be an integer."
            )

        if overall_score < 0 or overall_score > 100:
            raise ValueError(
                "Overall score must be between 0 and 100."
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