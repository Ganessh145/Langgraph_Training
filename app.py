
from fastapi import FastAPI
from pydantic import BaseModel
import os
from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-4.1-mini")

client = OpenAI(base_url=OPENROUTER_BASE_URL, api_key=OPENROUTER_API_KEY)

app = FastAPI(title="Insurance Helpdesk Bot Backend")

class ClaimRequest(BaseModel):
    claim_note: str

def call_llm(prompt):
    response = client.chat.completions.create(
        model=OPENROUTER_MODEL,
        messages=[
            {"role": "system", "content": "You are an insurance automation assistant."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.2
    )
    return response.choices[0].message.content

@app.post("/claim-assist")
def claim_assist(request: ClaimRequest):
    prompt = f"""
    Analyze the insurance claim note and return:
    - Claim Summary
    - Claim Type
    - Risk Level
    - Missing Documents
    - Recommended Action

    Claim Note:
    {request.claim_note}
    """
    result = call_llm(prompt)
    return {"status": "success", "ai_response": result}
