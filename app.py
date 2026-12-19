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
        box-shadow: 0 8px 20px rgba(45, 106, 79, 0.22); margin-bottom: 18px;
    }
    .battery-bar-bg {
        background: rgba(255,255,255,0.22); border-radius: 99px; height: 18px;
        width: 100%; overflow: hidden; margin: 10px 0 6px 0;
    }
    .battery-bar-fill {
        background: #95d5b2; height: 100%; border-radius: 99px; transition: width 0.4s ease;
    }
    .coach-bubble {
        background: #f0f7f4; border-left: 4px solid #2d6a4f;
        padding: 14px 16px; border-radius: 12px; color: #1b4332;
        font-size: 0.94rem; margin: 12px 0; line-height: 1.45;
    }
    .workout-card {
        background: #ffffff; border: 1px solid #d8e2dc;
        padding: 16px; border-radius: 16px; margin-bottom: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.03);
    }
    div.stButton > button { border-radius: 12px; font-weight: 600; padding: 0.55rem 1rem; }
</style>
""", unsafe_allow_html=True)

# --- INITIALIZE SESSION STATE ---
if "meals" not in st.session_state:
    st.session_state.meals = []
if "workouts" not in st.session_state:
    st.session_state.workouts = []
if "weights" not in st.session_state:
    st.session_state.weights = pd.DataFrame(columns=["Date", "Weight"])
if "pauses" not in st.session_state:
    st.session_state.pauses = 0
if "last_meal_time" not in st.session_state:
    st.session_state.last_meal_time = None
if "profile" not in st.session_state:
    st.session_state.profile = {
        "style": "Walking & Home Movement (No Gym)",
        "minutes": 20,
        "goal_weight": 165.0,
        "step_goal": 7500
    }

# --- CALCULATE TODAY'S SATIETY & MOVEMENT BATTERY ---
today_str = date.today().strftime("%b %d")
todays_meals = [m for m in st.session_state.meals if m["Time"].startswith(today_str)]
todays_workouts = [w for w in st.session_state.workouts if w["Time"].startswith(today_str)]

meal_charge = sum(m.get("Charge", 25) for m in todays_meals)
move_charge = sum(w.get("Charge", 20) for w in todays_workouts)
pause_charge = st.session_state.pauses * 10
battery_pct = min(100, meal_charge + move_charge + pause_charge)

active_days = len(
    set(m["Time"].split(",")[0] for m in st.session_state.meals) |
    set(w["Time"].split(",")[0] for w in st.session_state.workouts)
)

# --- HERO HEADER: VISUAL BATTERY ---
battery_msg = (
    "Charge your battery: log a protein meal (+35%) or today's movement (+20%)." if battery_pct == 0 else
    "Great start! Protein + movement keeps hunger steady and protects lean muscle." if battery_pct < 75 else
    "Peak charge! You've nailed today's satiety and metabolism targets."
)

st.markdown(f"""
<div class="hero-card">
    <div style="display:flex; justify-content:space-between; align-items:center;">
        <span style="font-size:1.35rem; font-weight:700;">🥗 Plate & Pace</span>
        <span style="background:rgba(255,255,255,0.18); padding:4px 10px; border-radius:99px; font-size:0.8rem;">
            🔥 {active_days} Active Day{'s' if active_days != 1 else ''}
        </span>
    </div>
    <div style="margin-top:14px; font-size:0.92rem; font-weight:600;">
        Daily Satiety & Vitality Battery: {battery_pct}%
    </div>
    <div class="battery-bar-bg">
        <div class="battery-bar-fill" style="width:{battery_pct}%;"></div>
    </div>
    <div style="font-size:0.84rem; opacity:0.92;">{battery_msg}</div>
</div>
""", unsafe_allow_html=True)

# --- 20-MINUTE FULLNESS NUDGE ---
if st.session_state.last_meal_time:
    elapsed_mins = int((time.time() - st.session_state.last_meal_time) / 60)
    if elapsed_mins < 20:
        st.info(f"⏳ **Digestion Window:** {20 - elapsed_mins} min left until fullness hormones peak. Sip water before grabbing seconds.")
    else:
        st.success("✅ **20-Minute Fullness Check:** Your brain has caught up to your stomach. Notice if you feel comfortably satisfied!")

# --- SIDEBAR: TRAINER PREFERENCES & SAVE/LOAD ---
with st.sidebar:
    st.header("🎯 Your Trainer Profile")
    st.caption("We adapt workouts to what you actually enjoy—never forcing exercises you hate.")

    style_options = [
        "Walking & Home Movement (No Gym)",
        "Weights & Strength Only (No Cardio)",
        "Cardio & Sports Only (No Weights)",
        "Balanced Strength + Cardio Mix"
    ]
    chosen_style = st.selectbox(
        "Preferred Movement Style",
        style_options,
        index=style_options.index(st.session_state.profile["style"])
    )
    chosen_mins = st.slider("Realistic Daily Time (minutes)", 10, 60, st.session_state.profile["minutes"], step=5)
    chosen_steps = st.slider("Daily Step Target (NEAT)", 4000, 12000, st.session_state.profile["step_goal"], step=500)
    chosen_goal_w = st.number_input("Goal Weight (for protein target)", 90.0, 400.0, st.session_state.profile["goal_weight"], step=1.0)

    if st.button("Save Preferences", use_container_width=True):
        st.session_state.profile = {
            "style": chosen_style,
            "minutes": chosen_mins,
            "goal_weight": chosen_goal_w,
            "step_goal": chosen_steps
        }
        st.success("Trainer plan updated!")
        st.rerun()

    # Science-backed daily protein target (~0.7g per lb of goal body weight)
    protein_target = int(round(st.session_state.profile["goal_weight"] * 0.7))
    st.markdown(f"**Daily Protein Anchor:** ~**{protein_target}g/day** (protects muscle while losing fat).")

    st.markdown("---")
    api_key = st.text_input("Gemini API Key (optional)", type="password", help="Get a free key at google.com")

    st.subheader("💾 Save / Restore Data")
    backup_data = json.dumps({
        "meals": st.session_state.meals,
        "workouts": st.session_state.workouts,
        "weights": st.session_state.weights.to_dict(orient="records"),
        "pauses": st.session_state.pauses,
        "profile": st.session_state.profile
    })
    st.download_button("⬇️ Download Backup", data=backup_data, file_name="plate_pace_backup.json", mime="application/json", use_container_width=True)

    uploaded_backup = st.file_uploader("Restore Backup", type=["json"])
    if uploaded_backup and st.button("Load Backup", use_container_width=True):
        loaded = json.load(uploaded_backup)
        st.session_state.meals = loaded.get("meals", [])
        st.session_state.workouts = loaded.get("workouts", [])
        st.session_state.weights = pd.DataFrame(loaded.get("weights", []), columns=["Date", "Weight"])
        st.session_state.pauses = loaded.get("pauses", 0)
        st.session_state.profile = loaded.get("profile", st.session_state.profile)
        st.rerun()

# --- 5 TABS: NUTRITION, PERSONALIZED FITNESS, MEAL SOLVER, CRAVINGS, TREND ---
tab1, tab2, tab3, tab4, tab5 = st.tabs(["📸 Eat", "💪 Move", "🍳 Ideas", "⏸️ Crave", "📈 Trend"])

# --- TAB 1: 15-SECOND PLATE CHECK ---
with tab1:
    protein_goal = int(round(st.session_state.profile["goal_weight"] * 0.7))
    st.subheader("15-Second Plate Check")
    st.caption(f"Aim for 3–4 palm-sized protein portions today (~{protein_goal}g total) to stay full and protect muscle.")

    photo = st.camera_input("Snap meal (optional)") or st.file_uploader("Or upload photo", type=["jpg", "jpeg", "png"])

    c1, c2 = st.columns(2)
    with c1:
        p_check = st.checkbox("🥩 Palm of protein (+15%)")
        f_check = st.checkbox("🥦 Fist of fiber/veggies (+15%)")
    with c2:
        s_check = st.checkbox("🧘 Screen-free pace (+10%)")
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
                    "You are an encouraging personal trainer and nutrition coach. Never mention calories or guilt. "
                    "Analyze this meal photo in under 55 words: praise what supports fullness and muscle recovery "
                    "(protein/fiber), and suggest one tiny addition to stay satisfied longer."
                )
                res = client.models.generate_content(model="gemini-2.5-flash", contents=[img, prompt])
                feedback = res.text
            except Exception:
                feedback = "Photo saved! Check your Gemini API key in the sidebar if AI feedback didn't load."

        if not feedback:
            if charge >= 40:
                feedback = f"⚡ **+{charge}% Charge!** High protein + fiber keeps hunger quiet and protects lean muscle."
            else:
                tip = "a palm of protein" if not p_check else ("a fist of veggies/fiber" if not f_check else "putting screens away while eating")
                feedback = f"⚡ **+{charge}% Charge!** Logged without judgment. Next meal, add {tip} for stronger fullness."

        st.session_state.meals.insert(0, {
            "Time": datetime.now().strftime("%b %d, %I:%M %p"),
            "Charge": charge,
            "Summary": feedback[:60] + "..." if len(feedback) > 60 else feedback
        })
        st.markdown(f'<div class="coach-bubble">{feedback}</div>', unsafe_allow_html=True)
        time.sleep(0.4)
        st.rerun()

    if st.session_state.meals:
        st.markdown("#### Recent Meals")
        st.dataframe(pd.DataFrame(st.session_state.meals), use_container_width=True, hide_index=True)
        del_m_opts = [f"{i+1}. {m['Time']} (+{m['Charge']}%)" for i, m in enumerate(st.session_state.meals)]
        del_m = st.selectbox("Select meal log to delete", del_m_opts, key="del_m")
        if st.button("Delete Meal Entry", use_container_width=True):
            st.session_state.meals.pop(del_m_opts.index(del_m))
            st.rerun()

# --- TAB 2: ADAPTIVE PERSONAL TRAINER (PREFERENCE-BASED) ---
with tab2:
    style = st.session_state.profile["style"]
    mins = st.session_state.profile["minutes"]
    steps = st.session_state.profile["step_goal"]

    st.subheader("Your Custom Movement Plan")
    st.caption(f"Tailored to: **{style}** • **{mins} mins** • **{steps:,} daily steps**")

    energy = st.select_slider("How is your energy today?", options=["Low / Tired", "Normal", "High Energy"], value="Normal")

    # Tailor exact workout based on user's preference AND today's energy
    if energy == "Low / Tired":
        plan_title = "🔋 Recovery & NEAT Booster (10 Mins)"
        plan_body = (
            "When you're exhausted, forcing a hard workout spikes hunger and burnout. Do this instead:<br>"
            "• <strong>10-minute easy walk</strong> right after your largest meal (blunts blood sugar spikes).<br>"
            "• <strong>2 minutes of gentle stretching</strong> (hip flexors, chest, and shoulders).<br>"
            "• Focus on hitting your protein anchor today—consistency beats intensity!"
        )
    elif style == "Walking & Home Movement (No Gym)":
        plan_title = f"🚶 Brisk Walk + Bodyweight Tone ({mins} Mins)"
        plan_body = (
            f"No gym required. Keep your pace brisk enough that talking takes slight effort:<br>"
            f"• <strong>{max(10, mins - 5)} mins brisk outdoor or treadmill walk</strong>.<br>"
            "• <strong>5-minute muscle saver circuit (2 rounds):</strong> 10 chair/bodyweight squats, 8 incline pushups (hands on counter), 20-sec plank."
        )
    elif style == "Weights & Strength Only (No Cardio)":
        plan_title = f"🏋️ Metabolic Strength Session ({mins} Mins — Zero Cardio)"
        plan_body = (
            "Focus on controlled reps and adding 1–2 reps each week (progressive overload):<br>"
            "• <strong>Squat or Lunge pattern:</strong> 3 sets × 8–12 reps (rest 90s)<br>"
            "• <strong>Push (Bench/Overhead/Pushup):</strong> 3 sets × 8–12 reps (rest 90s)<br>"
            "• <strong>Pull (Dumbbell Row/Lat Pulldown):</strong> 3 sets × 10–12 reps (rest 90s)<br>"
            "• <em>Trainer Tip:</em> Take a casual 10-min walk later today for extra fat burn without formal cardio."
        )
    elif style == "Cardio & Sports Only (No Weights)":
        plan_title = f"🚴 Zone-2 Cardio + Core Protect ({mins} Mins)"
        plan_body = (
            f"Pick your favorite cardio (cycling, swimming, brisk incline walk, dance, or sport):<br>"
            f"• <strong>{max(15, mins - 5)} mins steady Zone-2 pace</strong> (conversational breathing—burns fat without spiking appetite).<br>"
            "• <strong>5-minute finisher:</strong> 2 sets of 12 glute bridges + 30-sec dead bug core hold to protect posture and muscle."
        )
    else:
        plan_title = f"⚡ Hybrid Strength & Conditioning ({mins} Mins)"
        plan_body = (
            f"Combines muscle retention with heart conditioning:<br>"
            f"• <strong>First {mins // 2} mins (Strength):</strong> Goblet squats, dumbbell rows, and overhead presses (3 rounds of 10 reps).<br>"
            f"• <strong>Last {mins - (mins // 2)} mins (Cardio):</strong> Brisk incline walk or cycling at a steady, sustainable pace."
        )

    st.markdown(f"""
    <div class="workout-card">
        <div style="font-weight:700; font-size:1.05rem; color:#1b4332; margin-bottom:8px;">{plan_title}</div>
        <div style="font-size:0.92rem; color:#2d3a34; line-height:1.5;">{plan_body}</div>
    </div>
    """, unsafe_allow_html=True)

    c_m1, c_m2 = st.columns(2)
    with c_m1:
        if st.button("✅ Complete Workout (+20%)", type="primary", use_container_width=True):
            st.session_state.workouts.insert(0, {
                "Time": datetime.now().strftime("%b %d, %I:%M %p"),
                "Activity": plan_title.split(" (")[0],
                "Charge": 20
            })
            st.rerun()
    with c_m2:
        if st.button(f"👟 Hit {steps:,} Steps (+15%)", use_container_width=True):
            st.session_state.workouts.insert(0, {
                "Time": datetime.now().strftime("%b %d, %I:%M %p"),
                "Activity": f"{steps:,} Daily Steps",
                "Charge": 15
            })
            st.rerun()

    if st.session_state.workouts:
        st.markdown("#### Movement Wins")
        st.dataframe(pd.DataFrame(st.session_state.workouts), use_container_width=True, hide_index=True)
        del_w_opts = [f"{i+1}. {w['Time']} — {w['Activity']}" for i, w in enumerate(st.session_state.workouts)]
        del_wo = st.selectbox("Select movement log to delete", del_w_opts, key="del_wo")
        if st.button("Delete Movement Entry", use_container_width=True):
            st.session_state.workouts.pop(del_w_opts.index(del_wo))
            st.rerun()

# --- TAB 3: ZERO-WILLPOWER FRIDGE-TO-PLATE SOLVER ---
with tab3:
    st.subheader("Zero-Willpower Meal Builder")
    st.caption("Too tired to decide? Pick 2–3 items you have and get an instant high-protein, high-satiety plate.")
    ingredients = st.multiselect(
        "What's in your kitchen right now?",
        ["Eggs", "Chicken Breast", "Greek Yogurt", "Canned Tuna", "Tofu", "Ground Turkey", "Cottage Cheese",
         "Bagged Salad", "Frozen Veggies", "Berries", "Apples", "Oats", "Tortillas", "Rice", "Cheese", "Avocado"],
        default=["Eggs", "Frozen Veggies", "Cheese"]
    )
    effort = st.radio("Prep effort:", ["⚡ 3-Minute Zero-Cook", "🍳 10-Minute Pan/Microwave"], horizontal=True)

    if st.button("Build My Plate", type="primary", use_container_width=True):
        if api_key and ingredients:
            try:
                client = genai.Client(api_key=api_key)
                prompt = (
                    f"Create one ultra-simple, high-protein, high-satiety weight-loss meal using ONLY: {', '.join(ingredients)}. "
                    f"Constraint: {effort}. No calorie counts. Give a catchy title and 3 short bullet steps under 70 words."
                )
                res = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
                st.markdown(f'<div class="coach-bubble">{res.text}</div>', unsafe_allow_html=True)
            except Exception as e:
                st.error(f"AI error: {e}")
        else:
            st.markdown(f"""
            <div class="coach-bubble">
                <strong>Quick Satiety Formula using {', '.join(ingredients[:3]) if ingredients else 'your staples'}:</strong><br>
                1. <strong>Protein Anchor:</strong> Start with 1–2 palm-sized portions of your protein to protect muscle.<br>
                2. <strong>Fiber Volume:</strong> Fill half the plate with your veggies or fruit to trigger stomach fullness.<br>
                3. <strong>Flavor & Satiety:</strong> Add a thumb-sized portion of healthy fat or cheese so the meal feels satisfying.
            </div>
            """, unsafe_allow_html=True)

# --- TAB 4: 90-SECOND CRAVING INTERCEPTOR ---
with tab4:
    st.subheader("Surf the 90-Second Urge")
    st.write("Cravings are neurological waves—they peak and dissolve in 90 seconds when you interrupt autopilot.")
    trigger = st.selectbox("What sparked this urge?", ["Stress or overwhelm", "Boredom / scrolling", "Saw or smelled a treat", "True physical stomach hunger"])

    if st.button("Start 90s Reset (+10% Battery)", type="primary", use_container_width=True):
        if trigger == "True physical stomach hunger":
            st.success("Honoring real hunger prevents late-night binges! Eat a protein-first mini-meal (Greek yogurt + berries, eggs, or turkey roll-ups).")
        else:
            bar = st.progress(0)
            msg = st.empty()
            for s in range(90, -1, -1):
                msg.markdown(f"### 🌊 {s}s — Sip cold water & exhale slowly...")
                bar.progress((90 - s) / 90)
                time.sleep(1)
            st.session_state.pauses += 1
            msg.success("🎉 Craving wave surfed! +10% Battery earned. If you still want a small treat, enjoy it slowly and guilt-free.")
            st.rerun()

# --- TAB 5: 7-DAY MOVING AVERAGE WEIGHT TREND ---
with tab5:
    st.subheader("True Weight Trend")
    st.caption("Never panic over a 2-lb overnight jump—that's water and glycogen from workouts. Watch the smooth green trend line.")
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
        del_w = st.selectbox("Select weight log to delete", w_labels, key="del_w")
        if st.button("Delete Weight Entry", use_container_width=True):
            st.session_state.weights = st.session_state.weights.drop(index=w_labels.index(del_w)).reset_index(drop=True)
            st.rerun()
    else:
        st.info("Log your first weight above to start your smoothed trend line.")
