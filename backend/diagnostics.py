import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

MODEL = "openai/gpt-oss-120b"

def diagnose_api(result, history):

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is missing from .env")

    client = Groq(api_key=api_key)

    system_prompt = """
    You are an experienced Application Support Engineer
    and API troubleshooting specialist.

    Analyze the API monitoring evidence.

    Explain what happened, possible causes, and practical
    troubleshooting steps.

    Rules:
    - Separate confirmed facts from possible causes.
    - Never invent server-side information.
    - Do not claim a root cause without evidence.
    - Explain healthy and unhealthy API results.
    - Keep explanations clear and practical.
    """

    user_prompt = f"""
    CURRENT RESULT:
    {json.dumps(result, indent=2)}

    RECENT MONITORING HISTORY:
    {json.dumps(history[-10:], indent=2)}

    Use these headings:

    ## Incident Summary
    ## Technical Explanation
    ## Possible Causes
    ## Troubleshooting Steps
    ## Recommended Actions
    """

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.2,
        max_completion_tokens=1200
    )

    return response.choices[0].message.content