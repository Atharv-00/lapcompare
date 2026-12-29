import json, time
from urllib.request import urlopen, Request
from urllib.parse import quote
import pandas as pd
import streamlit as st

@st.cache_data
def get(path):
    req = Request("https://api.openf1.org/v1/" + path, headers={"User-Agent": "lapcompare"})
    time.sleep(0.5)
    with urlopen(req) as r:
        return pd.DataFrame(json.load(r))

def fastest_lap(key, number):
    laps = get(f"laps?session_key={key}&driver_number={number}").dropna(subset=["lap_duration", "date_start"])
    best = laps.loc[laps["lap_duration"].idxmin()]
    start = pd.to_datetime(best["date_start"])
    end = start + pd.Timedelta(seconds=best["lap_duration"])
    tel = get(f"car_data?session_key={key}&driver_number={number}"
              f"&date%3E={quote(start.isoformat())}&date%3C={quote(end.isoformat())}")
    t = pd.to_datetime(tel["date"], format="ISO8601")
    tel["distance"] = (tel["speed"] / 3.6 * t.diff().dt.total_seconds().fillna(0)).cumsum()
    return tel

st.title("LapCompare")
year = st.selectbox("Season", [2024, 2025, 2026])
sessions = get(f"sessions?year={year}&session_name=Qualifying")
country = st.selectbox("Country", sessions["country_name"].unique())
matches = sessions[sessions["country_name"] == country]
place = st.selectbox("Circuit", matches["circuit_short_name"])
key = matches[matches["circuit_short_name"] == place]["session_key"].iloc[0]

drivers = get(f"drivers?session_key={key}")
numbers = dict(zip(drivers["name_acronym"], drivers["driver_number"]))
chosen = st.multiselect("Drivers", list(numbers), max_selections=2)

if len(chosen) == 2:
    data = pd.concat(fastest_lap(key, numbers[d]).assign(driver=d) for d in chosen)
    for col in ["speed", "throttle", "brake"]:
        st.subheader(col.title())
        st.line_chart(data, x="distance", y=col, color="driver")