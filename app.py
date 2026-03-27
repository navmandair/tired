import streamlit as st
import numpy as np
import requests

# -----------------------------
# CONFIG
# -----------------------------
API_KEY = "YOUR_API_KEY"
BASE_URL = "https://api.api-tennis.com/tennis/"

# -----------------------------
# Player Class
# -----------------------------
class Player:
    def __init__(self, name, elo, surface_elo,
                 first_serve_pct, first_serve_pts_won,
                 second_serve_pts_won,
                 aces_per_match, double_faults,
                 return_pts_won, break_pts_converted,
                 break_pts_saved,
                 recent_form):

        self.name = name
        self.elo = elo
        self.surface_elo = surface_elo
        self.first_serve_pct = first_serve_pct
        self.first_serve_pts_won = first_serve_pts_won
        self.second_serve_pts_won = second_serve_pts_won
        self.aces_per_match = aces_per_match
        self.double_faults = double_faults
        self.return_pts_won = return_pts_won
        self.break_pts_converted = break_pts_converted
        self.break_pts_saved = break_pts_saved
        self.recent_form = recent_form


# -----------------------------
# API CALL
# -----------------------------
def get_player_data(name):
    params = {
        "method": "get_players",
        "player_key": name,
        "APIkey": API_KEY
    }
    response = requests.get(BASE_URL, params=params)
    return response.json()


# -----------------------------
# MAP DATA (SIMPLIFIED)
# -----------------------------
def map_to_player(api_data, name):
    try:
        player_info = api_data['result'][0]
        ranking = float(player_info.get("player_rank", 100))
    except:
        ranking = 100

    # Convert ranking → rough Elo proxy
    elo = 2000 - ranking * 5

    return Player(
        name=name,
        elo=elo,
        surface_elo=elo,

        first_serve_pct=0.62,
        first_serve_pts_won=0.72,
        second_serve_pts_won=0.50,
        aces_per_match=5,
        double_faults=3,

        return_pts_won=0.38,
        break_pts_converted=0.40,
        break_pts_saved=0.60,

        recent_form=0.6
    )


# -----------------------------
# MODEL
# -----------------------------
def serve_strength(p):
    return (
        0.25 * p.first_serve_pct +
        0.35 * p.first_serve_pts_won +
        0.25 * p.second_serve_pts_won +
        0.10 * p.aces_per_match -
        0.05 * p.double_faults
    )


def return_strength(p):
    return (
        0.5 * p.return_pts_won +
        0.3 * p.break_pts_converted +
        0.2 * (1 - p.break_pts_saved)
    )


def elo_probability(p1, p2):
    return 1 / (1 + 10 ** ((p2.surface_elo - p1.surface_elo) / 400))


def predict(p1, p2):
    base = elo_probability(p1, p2)

    adjustment = (
        0.25 * (serve_strength(p1) - serve_strength(p2)) +
        0.35 * (return_strength(p1) - return_strength(p2)) +
        0.20 * (p1.recent_form - p2.recent_form)
    )

    prob = np.clip(base + adjustment, 0.01, 0.99)

    return prob


# -----------------------------
# UI
# -----------------------------
st.title("🎾 Tennis Match Predictor")

st.write("Enter two players to predict win probability")

player1_name = st.text_input("Player 1", "Novak Djokovic")
player2_name = st.text_input("Player 2", "Carlos Alcaraz")

if st.button("Predict Match"):

    with st.spinner("Fetching data..."):
        p1_data = get_player_data(player1_name)
        p2_data = get_player_data(player2_name)

        p1 = map_to_player(p1_data, player1_name)
        p2 = map_to_player(p2_data, player2_name)

        prob = predict(p1, p2)

    st.subheader("📊 Results")

    st.write(f"**{p1.name} win probability:** {prob:.2%}")
    st.write(f"**{p2.name} win probability:** {(1 - prob):.2%}")

    st.progress(int(prob * 100))

    st.subheader("🧠 Model Breakdown")
    st.write(f"Elo (approx): {p1.elo:.0f} vs {p2.elo:.0f}")
