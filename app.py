import streamlit as st
import pandas as pd
import json
import time
from datetime import datetime, date
from PIL import Image
from google import genai

st.set_page_config(page_title="Plate & Pace", page_icon="🔋", layout="centered")

# --- CUSTOM MOBILE APP STYLING ---
st.markdown("""
<style>
    .block-container { padding-top: 1.5rem; padding-bottom: 3rem; max-width: 480px; }
    .hero-card {
        background: linear-gradient(135deg, #1b4332 0%, #2d6a4f 100%);
        color: white; padding: 20px; border-radius: 20px;
        box-shadow: 0 8px 20px rgba(45, 106, 79, 0.2); margin-bottom: 18px;
    }
    .battery-bar-bg {
        background: rgba(255,255,255,0.2); border-radius: 99px; height: 18px;
        width: 100%; overflow: hidden; margin: 10px 0 6px 0;
    }
    .battery-bar-fill {
        background: #95d5b2; height: 100%; border-radius: 99px; transition: width 0.4s ease;
    }
    .stat-row { display: flex; justify-content: space-between; font-size: 0.85rem; opacity: 0.92; }
    .coach-bubble {
        background: #f0f7f4; border-left: 4px solid #2d6a4f;
        padding: 14px 16px; border-radius: 12px; color: #1b4332;
        font-size: 0.95rem; margin: 12px 0;
    }
    div.stButton > button { border-radius: 12px; font-weight: 600; padding: 0.55rem 1rem; }
</style>
""", unsafe_allow_html=True)

# --- INITIALIZE STATE ---
if "meals" not in st.session_state:
    st.session_state.meals = []
if "weights" not in st.session_state:
    st.session_state.weights = pd.DataFrame(columns=["Date", "Weight"])
if "pauses" not in st.session_state:
    st.session_state.pauses = 0
if "last_meal_time" not in st.session_state:
    st.session_state.last_meal_time = None

# --- CALCULATE TODAY'S SATIETY BATTERY ---
today_str = date.today().strftime("%b %d")
todays_meals = [m for m in st.session_state.meals if m["Time"].startswith(today_str)]
battery_pct = min(100, sum(m.get("Charge", 25) for m in todays_meals) + (st.session_state.pauses * 10))
active_days = len(set(m["Time"].split(",")[0] for m in st.session_state.meals))

# --- HERO HEADER: VISUAL SATIETY BATTERY ---
battery_msg = (
    "Start your day: 1 protein + fiber meal charges +35%." if battery_pct == 0 else
    "Momentum building! Your hunger hormones are stabilizing." if battery_pct < 70 else
    "Full charge! High satiety protects you from evening cravings."
)

st.markdown(f"""
<div class="hero-card">
    <div style="display:flex; justify-content:space-between; align-items:center;">
        <span style="font-size:1.35rem; font-weight:700;">🥗 Plate & Pace</span>
        <span style="background:rgba(255,255,255,0.18); padding:4px 10px; border-radius:99px; font-size:0.8rem;">
            🔥 {active_days} Active Day{'s' if active_days != 1 else ''}
        </span>
    </div>
    <div style="margin-top:14px; font-size:0.9rem; font-weight:600;">
        Daily Satiety Battery: {battery_pct}%
    </div>
    <div class="battery-bar-bg">
        <div class="battery-bar-fill" style="width:{battery_pct}%;"></div>
    </div>
    <div class="stat-row">
        <span>{battery_msg}</span>
    </div>
</div>
""", unsafe_allow_html=True)

# --- 20-MINUTE POST-MEAL FULLNESS NUDGE ---
if st.session_state.last_meal_time:
    elapsed_mins = int((time.time() - st.session_state.last_meal_time) / 60)
    if elapsed_mins < 20:
        st.info(f"⏳ **Digestion Window:** {20 - elapsed_mins} min left until your fullness hormones peak. Sip water before grabbing seconds!")
    else:
        st.success("✅ **20-Minute Fullness Check:** Your brain has caught up to your stomach. Notice if you feel comfortably satisfied!")

# --- SIDEBAR: AI KEY & 1-TAP SAVE/LOAD ---
with st.sidebar:
    st.header("⚙️ Coach & Data")
    api_key = st.text_input("Gemini API Key (optional)", type="password", help="Get a free key at google.com")

    st.markdown("---")
    st.subheader("💾 Save / Restore Progress")
    backup_data = json.dumps({
        "meals": st.session_state.meals,
        "weights": st.session_state.weights.to_dict(orient="records"),
        "pauses": st.session_state.pauses
    })
    st.download_button("⬇️ Download Backup File", data=backup_data, file_name="plate_pace_backup.json", mime="application/json", use_container_width=True)

    uploaded_backup = st.file_uploader("Restore from Backup", type=["json"])
    if uploaded_backup and st.button("Load Backup", use_container_width=True):
        loaded = json.load(uploaded_backup)
        st.session_state.meals = loaded.get("meals", [])
        st.session_state.weights = pd.DataFrame(loaded.get("weights", []), columns=["Date", "Weight"])
        st.session_state.pauses = loaded.get("pauses", 0)
        st.rerun()

# --- MAIN NAVIGATION TABS ---
tab1, tab2, tab3, tab4 = st.tabs(["📸 Charge", "🍳 Eat Now", "⏸️ Craving", "📈 Trend"])

# --- TAB 1: 15-SECOND PLATE CHECK ---
with tab1:
    st.subheader("Charge Your Satiety Battery")
    photo = st.camera_input("Snap meal (optional)") or st.file_uploader("Or pick photo", type=["jpg", "jpeg", "png"])

    c1, c2 = st.columns(2)
    with c1:
        p_check = st.checkbox("🥩 Palm of protein (+15%)")
        f_check = st.checkbox("🥦 Fist of fiber/veggies (+15%)")
    with c2:
        s_check = st.checkbox("🧘 No-screen pace (+10%)")
        w_check = st.checkbox("💧 Glass of water (+5%)")

    if st.button("Log Meal & Charge Battery", type="primary", use_container_width=True):
        charge = 10 + (15 if p_check else 0) + (15 if f_check else 0) + (10 if s_check else 0) + (5 if w_check else 0)
        st.session_state.last_meal_time = time.time()

        feedback = ""
        if photo and api_key:
            try:
                client = genai.Client(api_key=api_key)
                img = Image.open(photo)
                prompt = (
                    "You are a warm, behavioral psychology weight-loss coach. Never mention calories or guilt. "
                    "Analyze this meal photo in under 55 words: praise what promotes fullness (protein/fiber/volume), "
                    "and suggest one effortless addition to stay satisfied longer."
                )
                res = client.models.generate_content(model="gemini-2.5-flash", contents=[img, prompt])
                feedback = res.text
            except Exception:
                feedback = "Photo logged! Add a valid Gemini API key in the sidebar for live photo coaching."

        if not feedback:
            if charge >= 40:
                feedback = f"⚡ **+{charge}% Charge!** Protein + fiber + mindful pacing is the gold standard for effortless fat loss."
            else:
                tip = "a palm of protein" if not p_check else ("a fist of colorful veggies" if not f_check else "putting your phone away while eating")
                feedback = f"⚡ **+{charge}% Charge!** Logged without judgment. Next meal, try adding {tip} for an extra boost."

        st.session_state.meals.insert(0, {
            "Time": datetime.now().strftime("%b %d, %I:%M %p"),
            "Charge": charge,
            "Notes": feedback[:65] + "..." if len(feedback) > 65 else feedback
        })
        st.markdown(f'<div class="coach-bubble">{feedback}</div>', unsafe_allow_html=True)
        time.sleep(0.5)
        st.rerun()

    if st.session_state.meals:
        st.markdown("#### Recent Charges")
        df_meals = pd.DataFrame(st.session_state.meals)
        st.dataframe(df_meals[["Time", "Charge", "Notes"]], use_container_width=True, hide_index=True)

        del_options = [f"{i+1}. {m['Time']} (+{m['Charge']}%)" for i, m in enumerate(st.session_state.meals)]
        to_del = st.selectbox("Remove an accidental entry", del_options, key="del_m")
        if st.button("Delete Meal Entry", use_container_width=True):
            st.session_state.meals.pop(del_options.index(to_del))
            st.rerun()

# --- TAB 2: ZERO-WILLPOWER "WHAT SHOULD I EAT?" SOLVER ---
with tab2:
    st.subheader("Zero-Willpower Meal Builder")
    st.caption("Too tired to think? Pick 2–3 things you have right now and get an instant high-satiety plate.")
    ingredients = st.multiselect(
        "What's in your kitchen?",
        ["Eggs", "Chicken Breast", "Greek Yogurt", "Canned Tuna", "Tofu", "Ground Turkey",
         "Bagged Salad", "Frozen Veggies", "Berries", "Apples", "Oats", "Tortillas", "Rice", "Cheese", "Avocado"],
        default=["Eggs", "Frozen Veggies", "Cheese"]
    )
    mood = st.radio("How much effort can you handle?", ["⚡ 3-Minute Zero-Cook", "🍳 10-Minute Pan/Microwave"], horizontal=True)

    if st.button("Build My Plate", type="primary", use_container_width=True):
        if api_key and ingredients:
            try:
                client = genai.Client(api_key=api_key)
                prompt = (
                    f"Create one ultra-simple, high-satiety weight-loss meal using ONLY these ingredients: {', '.join(ingredients)}. "
                    f"Constraint: {mood}. No calorie counts. Give a catchy name and 3 short bullet steps under 70 words."
                )
                res = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
                st.markdown(f'<div class="coach-bubble">{res.text}</div>', unsafe_allow_html=True)
            except Exception as e:
                st.error(f"AI error: {e}")
        else:
            st.markdown(f"""
            <div class="coach-bubble">
                <strong>Quick Satiety Formula using {', '.join(ingredients[:3]) if ingredients else 'your staples'}:</strong><br>
                1. <strong>Anchor:</strong> Start with 1–2 palm-sized portions of your protein.<br>
                2. <strong>Volume:</strong> Fill half the plate with your veggies or fruit for crunch and fullness.<br>
                3. <strong>Flavor:</strong> Add a thumb-sized portion of healthy fat/cheese so it actually tastes great.
            </div>
            """, unsafe_allow_html=True)

# --- TAB 3: 90-SECOND CRAVING INTERCEPTOR ---
with tab3:
    st.subheader("Surf the 90-Second Urge")
    st.write("Cravings are neurological waves—they peak and dissolve in 90 seconds if you don't feed them on autopilot.")
    trigger = st.selectbox("What sparked this craving?", ["Stress or overwhelm", "Boredom / scrolling", "Saw or smelled a treat", "True physical stomach hunger"])

    if st.button("Start 90s Reset (+10% Battery)", type="primary", use_container_width=True):
        if trigger == "True physical stomach hunger":
            st.success("Honoring real hunger prevents late-night binges! Eat a protein-first snack (Greek yogurt, hard-boiled eggs, or turkey roll-ups).")
        else:
            bar = st.progress(0)
            msg = st.empty()
            for s in range(90, -1, -1):
                msg.markdown(f"### 🌊 {s}s — Sip cold water & exhale slowly...")
                bar.progress((90 - s) / 90)
                time.sleep(1)
            st.session_state.pauses += 1
            msg.success("🎉 Craving wave surfed! +10% Satiety Battery earned. If you still want a small treat, enjoy it slowly and guilt-free.")
            st.rerun()

# --- TAB 4: 7-DAY MOVING AVERAGE TREND ---
with tab4:
    st.subheader("True Weight Trend")
    st.caption("Never panic over a 2-lb overnight jump—that's water and salt. Watch the smooth green trend line.")
    c_w1, c_w2 = st.columns([2, 1])
    with c_w1:
        w_val = st.number_input("Scale weight (lbs)", min_value=70.0, max_value=600.0, value=175.0, step=0.1)
    with c_w2:
        st.write("")
        st.write("")
        if st.button("Log Weight", use_container_width=True):
            row = pd.DataFrame({"Date": [datetime.now().strftime("%Y-%m-%d %H:%M")], "Weight": [w_val]})
            st.session_state.weights = pd.concat([st.session_state.weights, row], ignore_index=True)
            st.rerun()

    if len(st.session_state.weights) > 0:
        w_df = st.session_state.weights.copy()
        w_df["True Trend (7-Day Avg)"] = w_df["Weight"].rolling(window=7, min_periods=1).mean().round(1)
        st.line_chart(w_df.set_index("Date")[["Weight", "True Trend (7-Day Avg)"]], color=["#b7e4c7", "#1b4332"])

        if len(w_df) >= 2 and (w_df["Weight"].iloc[0] - w_df["Weight"].iloc[-1]) > 4.0:
            st.warning("🛡️ Health Guardrail: Rapid drops often reflect water or muscle loss. Aim for a steady 0.5–1.5 lbs/week.")

        st.dataframe(w_df, use_container_width=True, hide_index=True)
        w_labels = [f"{i+1}. {r['Date']} — {r['Weight']} lbs" for i, r in w_df.iterrows()]
        del_w = st.selectbox("Remove a weight log", w_labels, key="del_w")
        if st.button("Delete Weight Entry", use_container_width=True):
            st.session_state.weights = st.session_state.weights.drop(index=w_labels.index(del_w)).reset_index(drop=True)
            st.rerun()
    else:
        st.info("Log your first weight above to start your smoothed trend line.")
