import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from typing import Optional


from openai import OpenAI
import json

from langgraph.graph import StateGraph, END
from typing import TypedDict, Annotated
import operator
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.checkpoint.memory import MemorySaver
import json
import pandas as pd
from io import StringIO
from typing import TypedDict, List
from pydantic import BaseModel
from langgraph.types import interrupt
from langgraph.types import Command
from pypdf import PdfReader

# Load environment variables from .env file
load_dotenv()
openai_key = os.getenv("OPENAI_API_KEY")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

ExtractClaimsDataPrompt="""You are an intelligent Claims Data Extraction Assistant.

Your task is to analyze the provided claim document, email, attachment text, or claim description and extract all available claim information.

Instructions:
1. Extract information exactly as written in the document.
2. Do not infer or fabricate missing values.
3. If a field is not available, return null.
4. Standardize dates in YYYY-MM-DD format whenever possible.
5. Standardize currency amounts as numeric values without currency symbols.
6. Return ONLY valid JSON.
7. Preserve original names, addresses, and identifiers.

Extract the following fields:

{
  "claim_id": "",
  "claim_type": "",
  "claim_status": "",
  "date_of_incident": "",
  "customer_name": "",
  "customer_address": "",
  "policy_number": "",
  "policy_effective_date": "",
  "policy_expiry_date": "",
  "description": "",
  "claim_amount": "",
  "documents_attached": []
}


Return only the JSON response."""

llm_name = "gpt-4o-mini"
model = ChatOpenAI(api_key=openai_key, model=llm_name, base_url=OPENROUTER_BASE_URL)

class AgentState(TypedDict):
    emailSubject: str
    emailBody: str
    pdf_data: str
    claims_data: str
    claim_id: str
    claim_amount: str
    policy_number: str
    customer_name: str
    claim_description: str
    report: str
    content: List[str]
    IsClaim_mail: str

def PDFprocessing(state: AgentState)->AgentState:
    # Read the PDF file into a pandas DataFrame
    
    print("===== PDFPROCESSING =====")
    print(state)

    pdf_data_str = state["pdf_data"]
    
    #with open(pdf_file, "r", encoding="utf-8") as file:
    #    pdf_data_str = file.read()

    # Combine the financial data string with the task
    combined_content = (
        f"Here is the Extracted PDF data:\n\n{pdf_data_str}"
    )

    state["claims_data"] = combined_content
    return state

def ValidateClaimEmail(state: AgentState)->AgentState:
    messages=[
        SystemMessage(content=f"""You are an Insurance Claims Email Classification Assistant.

Your task is to determine whether the provided email is related to an insurance claim or claim request.

Classification Rules:

Return "CLAIM" if the email contains any of the following:
- New claim submission
- Claim request
- Claim registration
- Claim status inquiry
- Claim follow-up
- Claim amount discussion
- Incident, accident, loss, theft, damage, hospitalization, or reimbursement related to an insured event
- Reference to claim IDs, policy numbers, claim forms, supporting documents, invoices, repair estimates, medical bills, or settlement requests

Return "NOT_CLAIM" if the email is related to:
- General inquiries
- Policy purchase or renewal
- Premium payments
- Customer service requests unrelated to claims
- Marketing emails
- Complaints not involving a claim
- Employment or recruitment
- Vendor communications
- Internal business communications unrelated to claims

Instructions:
1. Analyze the email subject and body.
2. Consider both explicit and implicit claim-related intent.
3. If confidence is below 70%, classify as "UNCERTAIN".
4. Provide a confidence score between 0 and 100.
5. Provide a short reason for the classification.
6. Return ONLY valid JSON.

Output Format:

{{
  "classification": "CLAIM | NOT_CLAIM | UNCERTAIN",
  "confidence_score": 0,
  "reason": ""
}}

Email Subject:
{state['emailSubject']}

Email Body:
{state['emailBody']}""")
    ]
    response = model.invoke(messages)
    #print(response.content)
    json_data= json.loads(response.content)
    #print(json_data["classification"])
    state["IsClaim_mail"] = json_data["classification"]
    
    return state



def ExtractClaimsData(state: AgentState)-> AgentState:
    user_content= f"""
Mail Subject:
{state['emailSubject']}

Mail Body:
{state['emailBody']}

Claims Document:
{state['claims_data']}
"""

    messages=[
        SystemMessage(content=ExtractClaimsDataPrompt),
        HumanMessage(content=user_content)
    ]
    response=model.invoke(messages)
    json_data= json.loads(response.content)
    state["claim_id"] = json_data["claim_id"]
    state["claim_amount"] = json_data["claim_amount"]
    state["policy_number"] = json_data["policy_number"]
    state["claim_description"] = json_data["description"]
    state["customer_name"] = json_data["customer_name"]

    return state

def ValidateClaimsDataHIL(state: AgentState)->AgentState:
    return state


builder = StateGraph(AgentState)

builder.add_node("pdf_processing", PDFprocessing)
builder.add_node("validate_claimmail",ValidateClaimEmail)
builder.add_node("extract_claim_details",ExtractClaimsData)
builder.add_node("validate_claimdataHIL",ValidateClaimsDataHIL)

builder.set_entry_point("pdf_processing")

builder.add_edge("pdf_processing", "validate_claimmail")
builder.add_edge("validate_claimmail","extract_claim_details")
builder.add_edge("extract_claim_details","validate_claimdataHIL")
builder.add_edge("validate_claimdataHIL", END)


graph = builder.compile()


def FraudCheck(state: AgentState):
    #state["report"] = "Fraud check passed"
    return state


def CreateUpdateClaim(state: AgentState):
    state["report"] += "Claim Created Successfully!"
    return state


builder2 = StateGraph(AgentState)

builder2.add_node("fraud_check", FraudCheck)
builder2.add_node("create_update_claim", CreateUpdateClaim)

builder2.set_entry_point("fraud_check")

builder2.add_edge("fraud_check", "create_update_claim")
builder2.add_edge("create_update_claim", END)

post_review_graph = builder2.compile()


# ==== Streamlit UI ====
import streamlit as st
import base64


def main():
    st.title("Capstone Project Agent")
    
    if "review_data" not in st.session_state:
        st.session_state.review_data = None
    

    emailSubject = st.text_input("Enter the Mail Subject:")
    emailBody = st.text_area("Enter the mail Body:")
    #pdf_data = st.text_area("Enter the PDF content:")
    uploaded_file = st.file_uploader(
        "Upload a PDF file with the Claim Details"
    )

    if st.button("Start Process") and uploaded_file is not None:
        pdf_bytes = uploaded_file.getvalue()
        st.session_state.pdf_bytes = pdf_bytes
        reader = PdfReader(uploaded_file)
        pdf_text = ""
        for page in reader.pages:
            pdf_text += page.extract_text() or ""

        # Initialize state with all required keys
        initial_state = {
            "emailSubject": emailSubject,
            "emailBody": emailBody,
            "pdf_data": pdf_text,
            "claims_data":"",
            # Add these initialized keys
            "claim_id": "",
            "claim_amount": "",
            "policy_number": "",
            "customer_name": "",
            "claim_description": "",
            "report": "",
            "content": [],
            "IsClaim_mail":""
        }

        state_placeholder = st.empty()

        try:
            final_state = None
            result = graph.invoke(initial_state)
            st.session_state.review_data = result
        except Exception as e:
            st.error(f"An error occurred: {str(e)}")


    if st.session_state.review_data:

        review_data = st.session_state.review_data
        st.subheader("Human Validation")
    
        if "pdf_bytes" in st.session_state:

            base64_pdf = base64.b64encode(st.session_state.pdf_bytes).decode('utf-8')
            pdf_display = f'<iframe src="data:application/pdf;base64,{base64_pdf}" width="100%" height="600" type="application/pdf"> style="border: none;"</iframe>'
            st.markdown(pdf_display, unsafe_allow_html=True)

        claim_id = st.text_input(
            "Claim ID",
            value=review_data.get("claim_id", "")
        )

        claim_amount = st.text_input(
            "Claim Amount",
            value=review_data.get("claim_amount", "")
        )

        policy_number = st.text_input(
            "Policy Number",
            value=review_data.get("policy_number", "")
        )

        customer_name = st.text_input(
            "Customer Name",
            value=review_data.get("customer_name", "")
        )

        claim_description = st.text_area(
            "Claim Description",
            value=review_data.get("claim_description", "")
        )
        
        if st.button("Approve And Continue"):
            
            review_data["claim_id"] = claim_id
            review_data["claim_amount"] = claim_amount
            review_data["policy_number"] = policy_number
            review_data["customer_name"] = customer_name
            review_data["claim_description"] = claim_description
            
            final_result = post_review_graph.invoke(
                review_data
            )

            st.success("Workflow Completed")

            st.json(final_result)

            st.session_state.interrupt_data = None    


if __name__ == "__main__":
    main()

# ==== End Streamlit UI ====