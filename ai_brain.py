import fitz  # PyMuPDF
import json
from thefuzz import fuzz
from groq import Groq
import os

GROQ_API_KEY = os.getenv("GROQ_API_KEY")



client = Groq(api_key=GROQ_API_KEY)

def get_groq_response(page_text, user_instruction):
    prompt = f"""
You are a PDF editing assistant.

PAGE CONTENT:
{page_text}

USER REQUEST:
"{user_instruction}"

TASK:
1. Identify the exact text (or short snippet) the user wants to change.
2. Generate the new replacement text.

RULES:
- Keep replacement text similar in length.
- Do NOT add extra content.
- Do NOT change formatting.
- Output ONLY valid JSON.

JSON FORMAT:
{{
  "target_snippet": "text to find",
  "replacement_text": "new text"
}}
"""

    try:
        completion = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2
        )

        raw = completion.choices[0].message.content.strip()
        clean = raw.replace("```json", "").replace("```", "")
        return json.loads(clean)

    except Exception as e:
        print("Groq error:", e)
        return None


def edit_pdf_page(doc, page_num, target_snippet, new_text):
    page = doc[page_num]

    rects = page.search_for(target_snippet)

    if not rects:
        blocks = page.get_text("blocks")
        best_score = 0
        best_rect = None

        for b in blocks:
            text = b[4].strip()
            score = fuzz.partial_ratio(target_snippet.lower(), text.lower())
            if score > 75 and score > best_score:
                best_score = score
                best_rect = fitz.Rect(b[0], b[1], b[2], b[3])

        if best_rect:
            rects = [best_rect]

    if not rects:
        return False, "Target text not found on selected page."

    for rect in rects:
        page.draw_rect(rect, color=(1, 1, 1), fill=(1, 1, 1))
        page.insert_textbox(
            rect,
            new_text,
            fontsize=11,
            fontname="helv",
            color=(0, 0, 0),
            align=0
        )

    return True, "Page updated successfully."
