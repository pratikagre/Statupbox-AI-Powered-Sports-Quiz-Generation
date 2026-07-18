import os
import json
import re
from dotenv import load_dotenv
from openai import OpenAI
from src.database import query_historic_facts
from src.search import get_live_news_context

def compile_quiz_data(sport, difficulty, provider=None, num_questions=4):
    """
    1. Gathers context from ChromaDB (Historical).
    2. Gathers context from DuckDuckGo (Live news).
    3. Blends them inside a grounded prompt.
    4. Connects to OpenAI or Gemini and generates the structured quiz.
    5. Returns parsed questions and unified context.
    """
    # Reload keys dynamically
    load_dotenv(override=True)
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

    # Create query to run against ChromaDB
    db_query = f"{sport} history cup championships rules records"
    db_matches = query_historic_facts(sport=sport, query_text=db_query, n_results=3)
    db_context = "\n".join(db_matches) if db_matches else "No offline historic data recorded."

    # Search the live web
    web_context = get_live_news_context(sport)

    # Combine historical and web contexts
    unified_context = f"=== HISTORICAL FACTS (ChromaDB) ===\n{db_context}\n\n=== LIVE INTERNET NEWS (DuckDuckGo) ===\n{web_context}"

    # Determine provider
    if not provider:
        if GEMINI_API_KEY:
            provider = "Gemini"
        elif OPENAI_API_KEY:
            provider = "OpenAI"
        else:
            raise ValueError("No API keys found. Please configure OPENAI_API_KEY or GEMINI_API_KEY in your .env file.")

    system_instruction = (
        "You are an expert sports quiz creator. Your job is to write multiple-choice quizzes "
        "relying strictly on the provided Context. Avoid hallucinations. Do not use facts not "
        "found in the Context below. If facts are scarce, make do with what you have, "
        "but keep details completely accurate to the text context.\n\n"
        f"CONTEXT DETAILS:\n{unified_context}"
    )

    user_prompt = (
        f"Generate exactly {num_questions} unique multiple-choice questions for the sport: {sport}.\n"
        f"Difficulty target: {difficulty}.\n\n"
        "You must output the result as a raw JSON object with the following structure:\n"
        "{\n"
        '  "quiz": [\n'
        "    {\n"
        '      "question": "Question text here",\n'
        '      "options": {\n'
        '        "A": "Option A text",\n'
        '        "B": "Option B text",\n'
        '        "C": "Option C text",\n'
        '        "D": "Option D text"\n'
        "      },\n"
        '      "correct_answer": "A",\n'
        '      "explanation": "Detailed explanation citing the facts from the context"\n'
        "    }\n"
        "  ]\n"
        "}\n"
        "Ensure all keys match exactly. Do not include markdown code block syntax (like ```json) in your raw response, "
        "or if you do, make sure the response is valid JSON inside it."
    )

    response_text = ""
    
    if provider.lower() == "gemini":
        if not GEMINI_API_KEY:
            raise ValueError("Gemini API key is not configured.")
        
        # Using the new google-genai library
        try:
            from google import genai
            from google.genai import types
            
            client = genai.Client(api_key=GEMINI_API_KEY)
            
            # Requesting structured output
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=f"{system_instruction}\n\n{user_prompt}",
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.7,
                )
            )
            response_text = response.text
        except Exception as e:
            # Try fallback to standard google-generativeai if importing or client fails
            print(f"google-genai client failed: {e}. Trying google-generativeai fallback...")
            try:
                import google.generativeai as old_genai
                old_genai.configure(api_key=GEMINI_API_KEY)
                model = old_genai.GenerativeModel("gemini-1.5-flash")
                
                # Combined prompt for old genai
                full_prompt = f"{system_instruction}\n\n{user_prompt}"
                response = model.generate_content(
                    full_prompt,
                    generation_config={"response_mime_type": "application/json"}
                )
                response_text = response.text
            except Exception as ex:
                raise RuntimeError(f"Failed to generate content using Gemini: {ex}")

    elif provider.lower() == "openai":
        if not OPENAI_API_KEY:
            raise ValueError("OpenAI API key is not configured.")
        
        client = OpenAI(api_key=OPENAI_API_KEY)
        try:
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.7
            )
            response_text = response.choices[0].message.content
        except Exception as e:
            raise RuntimeError(f"Failed to generate content using OpenAI: {e}")
    else:
        raise ValueError(f"Unknown provider: {provider}")

    # Parse questions
    parsed_questions = parse_quiz_response(response_text, sport, difficulty)
    
    # Also prepare a human-readable text output for easy copying (as requested by blueprints)
    formatted_text = format_questions_to_text(parsed_questions)

    return parsed_questions, formatted_text, unified_context


def parse_quiz_response(response_text, sport, difficulty):
    """
    Parses the response text (JSON or formatted text) into a structured list.
    """
    # Clean code block markdown if present
    clean_text = response_text.strip()
    if clean_text.startswith("```json"):
        clean_text = clean_text[7:]
    if clean_text.endswith("```"):
        clean_text = clean_text[:-3]
    clean_text = clean_text.strip()

    # Try parsing as JSON first
    try:
        data = json.loads(clean_text)
        if "quiz" in data:
            quiz_list = data["quiz"]
        elif isinstance(data, list):
            quiz_list = data
        else:
            quiz_list = []

        questions = []
        for item in quiz_list:
            # Map standard fields
            q_text = item.get("question", "")
            opts = item.get("options", {})
            corr = item.get("correct_answer") or item.get("correct") or "A"
            exp = item.get("explanation", "")

            # Double check formats
            if q_text and len(opts) >= 4:
                questions.append({
                    "question": q_text,
                    "options": {
                        "A": opts.get("A", ""),
                        "B": opts.get("B", ""),
                        "C": opts.get("C", ""),
                        "D": opts.get("D", "")
                    },
                    "correct": corr.strip().upper(),
                    "explanation": exp
                })
        if questions:
            return questions
    except Exception as e:
        print(f"JSON parsing failed: {e}. Falling back to text regex parsing.")

    # Fallback to Text Parsing
    return parse_quiz_text_fallback(response_text)


def parse_quiz_text_fallback(text):
    """
    Fallback parser using regex to extract structured questions from plain text.
    """
    questions = []
    blocks = text.split("---")
    for block in blocks:
        block = block.strip()
        if not block:
            continue

        q_match = re.search(r"Question:\s*(.*)", block, re.IGNORECASE)
        if not q_match:
            continue
        question_text = q_match.group(1).strip()

        options = {}
        for letter in ["A", "B", "C", "D"]:
            opt_match = re.search(rf"{letter}\)\s*(.*)", block, re.IGNORECASE)
            if not opt_match:
                opt_match = re.search(rf"{letter}\.\s*(.*)", block, re.IGNORECASE)
            if opt_match:
                options[letter] = opt_match.group(1).strip()

        ans_match = re.search(r"Correct\s*Answer:\s*([A-D])", block, re.IGNORECASE)
        correct_ans = ans_match.group(1).strip().upper() if ans_match else "A"

        exp_match = re.search(r"Explanation:\s*(.*)", block, re.IGNORECASE | re.DOTALL)
        explanation = exp_match.group(1).strip() if exp_match else ""

        if len(options) == 4:
            questions.append({
                "question": question_text,
                "options": options,
                "correct": correct_ans,
                "explanation": explanation
            })

    return questions


def format_questions_to_text(questions):
    """
    Formats parsed questions to a standard text copyable format.
    """
    lines = []
    for idx, q in enumerate(questions, 1):
        lines.append(f"Question {idx}: {q['question']}")
        lines.append(f"A) {q['options']['A']}")
        lines.append(f"B) {q['options']['B']}")
        lines.append(f"C) {q['options']['C']}")
        lines.append(f"D) {q['options']['D']}")
        lines.append(f"Correct Answer: {q['correct']}")
        lines.append(f"Explanation: {q['explanation']}")
        lines.append("---")
    return "\n".join(lines)
