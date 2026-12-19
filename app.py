import streamlit as st
import pandas as pd
from datetime import datetime
from PIL import Image
from google import genai
import time

st.set_page_config(page_title="Plate & Pace", page_icon="🥗", layout="centered")

# Initialize session state for logs and weights
if "meals" not in st.session_state:
    st.session_state.meals = []
if "weights" not in st.session_state:
    st.session_state.weights = pd.DataFrame(columns=["Date", "Weight"])

st.title("🥗 Plate & Pace")
st.caption("No calorie counting. Just AI satiety feedback, calm resets, and true trend tracking.")

# Optional AI API Key in sidebar for real photo analysis
with st.sidebar:
    st.header("AI Coach Settings")
    api_key = st.text_input("Gemini API Key (optional)", type="password", help="Get a free key at google.com to analyze meal photos automatically.")
    st.markdown("---")
    st.info("Healthy fat loss averages **0.5–1.5 lbs/week**. Daily scale jumps are mostly water—trust your 7-day trend.")

tab1, tab2, tab3 = st.tabs(["📸 Plate Check", "⏸️ 90s Craving Pause", "📈 7-Day Trend"])

# --- TAB 1: MEAL SATIETY & AI PHOTO CHECK ---
with tab1:
    st.subheader("15-Second Meal Satiety Check")
    photo = st.camera_input("Snap your meal") or st.file_uploader("Or upload a meal photo", type=["jpg", "jpeg", "png"])

    col1, col2 = st.columns(2)
    with col1:
        has_protein = st.checkbox("Palm-sized protein anchor")
        has_fiber = st.checkbox("Fist-sized veggies or fiber")
    with col2:
        slow_pace = st.checkbox("Eating seated, no screens")
        fullness = st.slider("Post-meal fullness (1=hungry, 5=comfortably full)", 1, 5, 4)

    if st.button("Analyze & Log Meal", type="primary", use_container_width=True):
        score = sum([has_protein, has_fiber, slow_pace])
        ai_advice = ""

        # If user added a photo AND an API key, run real AI vision coaching
        if photo and api_key:
            try:
                client = genai.Client(api_key=api_key)
                img = Image.open(photo)
                prompt = (
                    "You are an encouraging, non-judgmental weight-loss coach focused on satiety, "
                    "protein, and fiber—never calorie shame. Look at this meal photo and give: "
                    "1) A Satiety Rating (High, Moderate, or Light), "
                    "2) What looks great on the plate, and "
                    "3) One tiny, practical addition to stay full longer. Keep it under 60 words."
                )
                response = client.models.generate_content(model="gemini-2.5-flash", contents=[img, prompt])
                ai_advice = response.text
            except Exception as e:
                ai_advice = f"Photo saved! (AI note: check API key if vision feedback didn't load: {e})"

        if ai_advice:
            st.success(ai_advice)
        elif score == 3:
            st.success("High-Satiety Plate! Protein, fiber, and a calm pace will keep hunger steady for hours.")
        elif score >= 1:
            missing = "protein" if not has_protein else ("fiber/veggies" if not has_fiber else "a screen-free pace")
            st.info(f"Solid meal ({score}/3 habits). Next time, try adding {missing} to stretch your fullness.")
        else:
            st.info("Logged without judgment! Drink a full glass of water and give your fullness signals 20 minutes to register.")

        st.session_state.meals.insert(0, {
            "Time": datetime.now().strftime("%b %d, %I:%M %p"),
            "Habit Score": f"{score}/3",
            "Fullness": f"{fullness}/5"
        })

    if st.session_state.meals:
        st.markdown("#### Recent Check-Ins")
        st.dataframe(pd.DataFrame(st.session_state.meals), use_container_width=True, hide_index=True)

# --- TAB 2: 90-SECOND CRAVING PAUSE ---
with tab2:
    st.subheader("Ride Out the Craving Wave")
    st.write("Cravings peak and fade within 90 seconds when you interrupt autopilot. Sip water and breathe with the timer.")
    trigger = st.selectbox("What triggered this urge?", ["Stress / Tired", "Boredom", "Saw or smelled food", "Actual stomach hunger"])

    if st.button("Start 90-Second Reset", type="primary", use_container_width=True):
        if trigger == "Actual stomach hunger":
            st.success("True hunger! Eat a protein-and-fiber mini-meal (like Greek yogurt + berries or eggs + toast) without guilt.")
        else:
            bar = st.progress(0)
            status = st.empty()
            for sec in range(90, -1, -1):
                status.markdown(f"### ⏳ {sec} seconds left — breathe slowly...")
                bar.progress((90 - sec) / 90)
                time.sleep(1)
            status.success("Reset complete! Notice how the urge softened. Still want a bite? Enjoy a small portion mindfully.")

# --- TAB 3: 7-DAY MOVING AVERAGE WEIGHT TREND ---
with tab3:
    st.subheader("True Trend Weight (Ignores Water Fluctuations)")
    w_col1, w_col2 = st.columns([2, 1])
    with w_col1:
        new_weight = st.number_input("Today's weight (lbs)", min_value=70.0, max_value=600.0, value=175.0, step=0.1)
    with w_col2:
        st.write("")
        st.write("")
        if st.button("Log Weight", use_container_width=True):
            today_str = datetime.now().strftime("%Y-%m-%d %H:%M")
            new_row = pd.DataFrame({"Date": [today_str], "Weight": [new_weight]})
            st.session_state.weights = pd.concat([st.session_state.weights, new_row], ignore_index=True)

    if len(st.session_state.weights) > 0:
        df = st.session_state.weights.copy()
        df["7-Day Trend"] = df["Weight"].rolling(window=7, min_periods=1).mean().round(1)
        st.line_chart(df.set_index("Date")[["Weight", "7-Day Trend"]])

        # Red-flag safety check for rapid loss
        if len(df) >= 2 and (df["Weight"].iloc[0] - df["Weight"].iloc[-1]) > 4.0:
            st.warning("Safety Check: Losing weight too fast can cost muscle and energy. Aim for a gentle 0.5–1.5 lbs/week.")
    else:
        st.caption("Log your first weight above to see your smoothed trend line.")
