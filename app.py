
import os, json, re
import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(page_title="AI Startup Validator", page_icon="🚀", layout="wide")

MODEL = "gemini-2.5-flash"

VALIDATION_SCHEMA = {
    "overall_score": "0-100",
    "verdict": "Strong Go | Proceed with Caution | Pivot Needed | Not Recommended"
}

SYSTEM_PROMPT = f"""
You are an expert startup evaluator.
Return ONLY valid JSON.
Use this structure:
{{
  "idea_summary":"",
  "overall_score":0,
  "verdict":"",
  "category_scores": {{
    "problem_solution_fit":0,
    "market_opportunity":0,
    "competitive_landscape":0,
    "business_model":0,
    "technical_feasibility":0,
    "moat_differentiation":0
  }},
  "category_notes": {{}},
  "market_analysis": {{
    "market_size":"",
    "key_trends":"",
    "target_customer":""
  }},
  "competitors":[],
  "recommendations":[]
}}
"""

def extract_json(text):
    cleaned = text.strip()
    cleaned = re.sub(r"^```(json)?", "", cleaned)
    cleaned = re.sub(r"```$", "", cleaned)
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if not match:
        raise ValueError("No JSON found")
    return json.loads(match.group())

def score_bar(score, max_score=10, width=10):
    filled = round((score / max_score) * width)
    return ("█" * filled) + ("░" * (width - filled))

def validate_startup_idea(api_key, idea_text, use_web_search=True):
    client = genai.Client(api_key=api_key)

    cfg = {"system_instruction": SYSTEM_PROMPT}
    if use_web_search:
        cfg["tools"] = [types.Tool(google_search=types.GoogleSearch())]

    response = client.models.generate_content(
        model=MODEL,
        contents=f"Startup idea:\n\n{idea_text}",
        config=types.GenerateContentConfig(**cfg),
    )
    return extract_json(response.text)

st.title("🚀 AI Startup Idea Validator")

api_key = st.sidebar.text_input("Gemini API Key", type="password")
use_web = st.sidebar.checkbox("Use Live Web Search", value=True)

idea = st.text_area(
    "Describe your startup idea",
    height=220,
    placeholder="Problem, target users, solution, revenue model..."
)

if st.button("Validate Idea", use_container_width=True):
    if not api_key:
        st.error("Please enter Gemini API Key")
    elif not idea.strip():
        st.error("Please enter a startup idea")
    else:
        with st.spinner("Analyzing startup idea..."):
            try:
                report = validate_startup_idea(api_key, idea, use_web)

                st.success("Validation Completed")

                st.metric("Overall Score", report.get("overall_score", "N/A"))
                st.subheader(f"Verdict: {report.get('verdict','N/A')}")

                st.write(report.get("idea_summary", ""))

                st.subheader("Category Scores")
                scores = report.get("category_scores", {})
                notes = report.get("category_notes", {})

                for k, v in scores.items():
                    st.write(f"**{k.replace('_',' ').title()}**")
                    st.text(f"{score_bar(v)} {v}/10")
                    st.caption(notes.get(k, ""))

                st.subheader("Market Analysis")
                st.json(report.get("market_analysis", {}))

                st.subheader("Competitors")
                st.json(report.get("competitors", []))

                st.download_button(
                    "Download Report JSON",
                    data=json.dumps(report, indent=2),
                    file_name="startup_validation_report.json",
                    mime="application/json"
                )

            except Exception as e:
                st.error(f"Error: {e}")
