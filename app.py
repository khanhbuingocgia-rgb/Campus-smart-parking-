"""Campus Smart Parking: Streamlit dashboard for simulated lot-level data."""
import csv
import io
import sqlite3

import pandas as pd
import streamlit as st

from database import init_db, get_lots, apply_event, get_events
from parking_logic import ParkingError, filter_lots, distance_m, recommend_lots

st.set_page_config(page_title="Campus Smart Parking", page_icon="🅿️", layout="wide")


def simulate(lot_id, action, adjustment=None, note=""):
    """Callback runs before the dashboard is rendered again."""
    try:
        lot = apply_event(lot_id, action, adjustment, note)
        st.session_state["notice"] = (
            "success", f"{action.title()} recorded for {lot.name}. "
                       f"{lot.available} spaces available."
        )
    except (ParkingError, sqlite3.Error) as exc:
        st.session_state["notice"] = ("error", str(exc))


def card(lot):
    with st.container(border=True):
        st.subheader(lot.name)
        st.caption(lot.zone)
        if lot.status == "Full":
            st.markdown(":red[● Full]")
        else:
            st.markdown(":green[● Available]")
        st.metric("Available spaces", lot.available)
        col1, col2 = st.columns(2)
        col1.metric("Occupied", lot.occupied)
        col2.metric("Capacity", lot.capacity)
        st.progress(lot.occupied / lot.capacity,
                    text=f"{lot.utilization:.1f}% occupied")
        st.caption("Updated: " + lot.updated_at.replace("T", " ")[:19] + " (Taipei)")
        st.button("View area", key=f"view_{lot.id}",
                  on_click=lambda i=lot.id: st.session_state.update(selected_lot=i),
                  width="stretch")


init_db()
lots = get_lots()
lot_by_id = {lot.id: lot for lot in lots}
if "selected_lot" not in st.session_state:
    st.session_state.selected_lot = lots[0].id

st.title("Campus Smart Parking")
st.caption("National Taiwan University · Python Final Project")
st.info("Simulation only — fictional parking areas, capacities, coordinates and occupancy. "
        "Not connected to NTU's real-time parking system.", icon="ℹ️")

notice = st.session_state.pop("notice", None)
if notice:
    getattr(st, notice[0])(notice[1])

capacity = sum(lot.capacity for lot in lots)
occupied = sum(lot.occupied for lot in lots)
a, b, c, d = st.columns(4)
a.metric("Available spaces", capacity - occupied)
b.metric("Total spaces", capacity)
c.metric("Occupied spaces", occupied)
d.metric("Campus utilization", f"{100 * occupied / capacity:.1f}%")

dashboard, simulator, history = st.tabs(["Parking overview", "Vehicle simulator", "Event history"])

with dashboard:
    st.subheader("Find parking")
    left, middle, right = st.columns([2, 1, 1])
    query = left.text_input("Search parking areas", placeholder="Search by name or campus zone")
    status = middle.selectbox("Status", ["All", "Available", "Full"])
    sort = right.selectbox("Sort by", ["Name", "Most available", "Nearest to selected"])

    selected_id = st.selectbox("Selected parking area", list(lot_by_id),
                               format_func=lambda i: lot_by_id[i].name,
                               key="selected_lot")
    selected = lot_by_id[selected_id]
    visible = filter_lots(lots, query, status)
    if sort == "Most available":
        visible.sort(key=lambda lot: (-lot.available, lot.name))
    elif sort == "Nearest to selected":
        visible.sort(key=lambda lot: (distance_m(selected, lot), lot.name))
    else:
        visible.sort(key=lambda lot: lot.name)

    st.caption(f"{len(visible)} of {len(lots)} areas shown")
    if not visible:
        st.warning("No areas match your search and filters.")
    else:
        cols = st.columns(min(3, len(visible)))
        for index, lot in enumerate(visible):
            with cols[index % len(cols)]:
                card(lot)

    st.divider()
    st.subheader(f"Availability — {selected.name}")
    if selected.available == 0:
        st.warning("This area is full. Try one of the nearby areas with free spaces.")
        alternatives = recommend_lots(lots, selected)
        if alternatives:
            st.dataframe([
                {"Parking area": lot.name, "Zone": lot.zone,
                 "Available": lot.available,
                 "Approx. distance (m)": round(distance_m(selected, lot))}
                for lot in alternatives
            ], hide_index=True, width="stretch")
            st.caption("Distances are straight-line estimates from the selected area, not travel directions.")
        else:
            st.error("All parking areas are currently full.")
    else:
        st.success(f"{selected.available} of {selected.capacity} spaces are currently available.")

    with st.expander("Map of simulated parking areas"):
        points = pd.DataFrame([
            {"lat": lot.lat, "lon": lot.lon, "name": lot.name,
             "color": "#d1495b" if lot.status == "Full" else "#17845b"}
            for lot in lots
        ])
        st.map(points, color="color", size=35, zoom=15)
        st.caption("Green = available · Red = full. Coordinates are illustrative; map tiles may need internet.")

with simulator:
    st.subheader("Simulate vehicle movements")
    st.caption("Demonstration controls — not an official administrator portal.")
    sim_id = st.selectbox("Parking area to simulate", list(lot_by_id),
                          format_func=lambda i: lot_by_id[i].name, key="sim_lot")
    lot = lot_by_id[sim_id]
    m1, m2, m3 = st.columns(3)
    m1.metric("Capacity", lot.capacity)
    m2.metric("Occupied", lot.occupied)
    m3.metric("Available", lot.available)
    st.progress(lot.occupied / lot.capacity, text=f"{lot.utilization:.1f}% occupied")
    note = st.text_input("Event note (optional)", placeholder="Example: class demonstration")
    col1, col2 = st.columns(2)
    col1.button("Vehicle entry  +1", type="primary", width="stretch",
                on_click=simulate, args=(sim_id, "ENTRY", None, note))
    col2.button("Vehicle exit  −1", width="stretch",
                on_click=simulate, args=(sim_id, "EXIT", None, note))
    st.caption("Entry and exit remain clickable to demonstrate validation at full/empty boundaries.")
    st.divider()
    st.subheader("Manual occupancy adjustment")
    st.caption("Set an exact occupied-space count for testing or correcting simulated records.")
    with st.form("adjust_form"):
        target = st.number_input("New occupied-space count", value=lot.occupied,
                                 step=1, key=f"adjust_{lot.id}")
        reason = st.text_input("Reason (optional)", placeholder="Example: set up full-lot test")
        submitted = st.form_submit_button("Save adjustment")
    if submitted:
        simulate(sim_id, "ADJUST", int(target), reason)
        st.rerun()

with history:
    st.subheader("Parking event history")
    events = get_events()
    if not events:
        st.info("No events yet. Simulate an entry or exit to see it here.")
    else:
        event_area = st.selectbox("Filter by parking area", ["All"] + [lot.name for lot in lots])
        event_action = st.selectbox("Filter by action", ["All", "ENTRY", "EXIT", "ADJUST"])
        shown = [event for event in events
                 if (event_area == "All" or event["parking_area"] == event_area)
                 and (event_action == "All" or event["action"] == event_action)]
        if shown:
            st.dataframe(shown, hide_index=True, width="stretch")
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=list(shown[0]))
            writer.writeheader()
            writer.writerows(shown)
            st.download_button("Export filtered events (CSV)", output.getvalue(),
                               file_name="parking_events.csv", mime="text/csv")
        else:
            st.warning("No events match the selected filters.")
        st.caption("Timestamps use Taipei time (UTC+8). Invalid actions are not recorded as successful events.")

st.divider()
st.caption("Educational prototype · Python + Streamlit + SQLite")
