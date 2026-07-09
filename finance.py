# ==== Streamlit UI ====
import streamlit as st


def main():
    st.title("Financial Performance Reporting Agent")

    task = st.text_input(
        "Enter the task:",
        "Analyze the financial performance of our company (MyAICo.AI) compared to competitors",
    )
    competitors = st.text_area("Enter competitor names (one per line):").split("\n")
    max_revisions = st.number_input("Max Revisions", min_value=1, value=2)
    uploaded_file = st.file_uploader(
        "Upload a CSV file with the company's financial data", type=["csv"]
    )

    if st.button("Start Analysis") and uploaded_file is not None:
        # Read the uploaded CSV file
        csv_data = uploaded_file.getvalue().decode("utf-8")

        # Initialize state with all required keys
        initial_state = {
            "task": task,
            "competitors": [comp.strip() for comp in competitors if comp.strip()],
            "csv_file": csv_data,
            "max_revisions": max_revisions,
            "revision_number": 1,
            # Add these initialized keys
            "content": [],
            "financial_data": "",
            "analysis": "",
            "competitor_data": "",
            "comparison": "",
            "feedback": "",
            "report": "",
        }

        state_placeholder = st.empty()

        thread = {"configurable": {"thread_id": "1"}}

        


if __name__ == "__main__":
    main()

# ==== End Streamlit UI ====