"""Campus Smart Parking — map-first, pastel mobility interface."""
import csv
import io
import sqlite3
import json
from html import escape

import streamlit as st

from database import init_db, get_lots, apply_event, get_events
from parking_logic import ParkingError, filter_lots, distance_m, recommend_lots

st.set_page_config(page_title="Campus Smart Parking", page_icon="🅿️", layout="wide")

# Keep the complete interface styling in this file for simple GitHub updates.
st.markdown("""
<style>
:root {
  --rose:#a64e76; --rose-dark:#803753; --ink:#30282d;
  --muted:#74666d; --line:#e7dee3; --pink:#f8eaf1;
}
.stApp { background:#faf8f9; color:var(--ink); }
[data-testid="stHeader"] { background:#faf8f9e8; }
[data-testid="stAppViewContainer"] .block-container {
  max-width:1200px; padding:2.75rem 2rem 2rem;
}
.stApp h1,.stApp h2,.stApp h3,.stApp label {color:var(--ink);}
.stApp h2 {font-size:1.45rem; font-weight:700; letter-spacing:-.025em;}
.stApp h3 {font-size:1.05rem; font-weight:650;}
[data-testid="stCaptionContainer"] {color:var(--muted)!important;}
.mobility-header {display:flex; align-items:center; justify-content:space-between; gap:16px;
  padding:4px 0 15px; border-bottom:1px solid var(--line);}
.mobility-brand {display:flex; align-items:center; gap:11px;}
.brand-mark {width:40px; height:40px; flex-shrink:0; display:flex; align-items:center;
  justify-content:center; background:#a64e76; color:white; border-radius:12px;
  font-size:24px; font-weight:700; letter-spacing:-.04em;}
.mobility-brand h1 {font-size:1.32rem; margin:0; padding:0; line-height:1.25;
  letter-spacing:-.035em; font-weight:750;}
.mobility-brand p {font-size:.79rem; color:var(--muted); margin:3px 0 0;}
.demo-tag {display:inline-flex; align-items:center; gap:6px; white-space:nowrap;
  font-size:.75rem; font-weight:600; color:#83536a; padding:6px 10px;
  border:1px solid #ead5df; background:#f9eaf1; border-radius:999px;}
[data-testid="stMetric"] {background:transparent; border:none; padding:0 3px; min-height:0;}
[data-testid="stMetricValue"] {color:var(--ink); font-size:1.65rem; font-weight:700; letter-spacing:-.03em;}
[data-testid="stMetricLabel"] {color:var(--muted); font-size:.83rem;}
[data-testid="stTabs"] [role="tablist"] {gap:24px; border-bottom:1px solid var(--line);}
[data-testid="stTabs"] [role="tab"] {padding:.75rem 0; color:#75646e; background:transparent; }
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {color:#963d64; font-weight:650;}
[data-testid="stTabHighlight"] {background:#a64e76!important; height:3px!important;}
[data-testid="stHorizontalBlock"] {gap:1rem;}
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input,
[data-baseweb="select"] > div {background:#fff!important; color:var(--ink)!important;
  border-radius:11px!important;}
[data-baseweb="base-input"], [data-baseweb="input"] {background:#fff!important;}
[class*="st-key-lot_card_"] {background:#fff; border:1px solid #e9dfe4!important;
  border-radius:15px!important; padding:.9rem!important; box-shadow:0 2px 5px #63334807;}
[class*="st-key-lot_card_selected_"] {border:1.5px solid #bc7295!important; background:#fdf8fb;}
.lot-summary {display:flex; align-items:flex-start; justify-content:space-between; gap:9px;}
.lot-left {display:flex; align-items:center; gap:10px; min-width:0;}
.lot-symbol {display:grid; place-items:center; width:37px; height:37px;
  flex-shrink:0; border-radius:11px; background:#f5e5ee; color:#9b4671; font-weight:750; font-size:1.15rem;}
.lot-title {font-size:1rem; line-height:1.3; color:#30282d; font-weight:700;}
.lot-zone {font-size:.78rem; color:#74666d; margin-top:2px;}
.lot-availability {text-align:right; white-space:nowrap;}
.lot-num {font-size:1.5rem; line-height:1; font-weight:750; letter-spacing:-.04em;color:#96506f;}
.lot-num.is-full {color:#aa4d65;}
.lot-units {font-size:.72rem; color:#74666d; margin-top:4px;}
.lot-meta {display:flex; align-items:center; justify-content:space-between; gap:8px;
  color:#74666d; font-size:.76rem; margin-top:12px;}
.status-pill {display:inline-flex; align-items:center; gap:5px; padding:4px 8px; border-radius:999px;
  font-size:.73rem; font-weight:650;}
.status-pill.available {background:#e7f2e9; color:#3e6a50;}
.status-pill.full {background:#f8e5e9; color:#9b425b;}
[data-testid="stProgress"] [role="progressbar"] > div {background:#c081a0!important;}
[data-testid="stButton"] button, [data-testid="stFormSubmitButton"] button,
[data-testid="stDownloadButton"] button {border-radius:10px; border:1px solid #e6ceda;
  color:#884365; background:#fbf3f7; font-weight:600; min-height:40px;}
[data-testid="stButton"] button:hover, [data-testid="stFormSubmitButton"] button:hover,
[data-testid="stDownloadButton"] button:hover {border-color:#a64e76;background:#f4dfeb;color:#803753;}
[data-testid="stButton"] button[kind="primary"] {background:#a64e76;color:white;border-color:#a64e76;}
[data-testid="stButton"] button[kind="primary"]:hover {background:#873b5d;color:white;}
[data-testid="stDeckGlJsonChart"], [data-testid="stDeckGlJsonChart"] canvas {border-radius:14px;}
.map-legend {display:flex;gap:16px;align-items:center;flex-wrap:wrap;color:#74666d;font-size:.76rem;}
.legend-dot {width:11px;height:11px;border-radius:100%;display:inline-block;margin-right:5px;vertical-align:middle;}
.map-note {font-size:.76rem; color:#74666d; margin-top:5px;}
[class*="st-key-picked_detail"] {background:white; border:1px solid #e9dfe4!important;
  border-radius:15px!important; padding:1rem!important;}

/* Keep the light pastel interface readable even with a dark system theme. */
.stApp [data-testid="stMarkdownContainer"] p, .stApp [data-testid="stMetricLabel"] p {color:var(--ink)!important;}
[data-testid="stTabs"] [role="tab"] p {color:#75646e!important;}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p {color:#963d64!important;}
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stSelectbox"] [data-baseweb="select"] > div * {background:#fff!important;color:#30282d!important;}
[data-testid="stTextInput"] input::placeholder {color:#8a747f!important;opacity:1;}
[data-testid="stButton"] button:disabled {color:#8b6378!important;background:#f4e5ed!important;border-color:#e4cfda!important;opacity:1;}
[data-testid="stButton"] button p {color:inherit!important;}
[data-testid="stAlert"] {color:#44323c!important;}
/* Dark notices use white text in both Streamlit light and dark themes. */
.parking-notice {padding:1rem; border-radius:8px; color:#fff!important;
  font-size:1rem; line-height:1.5;}
.parking-notice-success {background:#103127;}
.parking-notice-info {background:#1e2b3b;}

[data-testid="stProgress"] [role="progressbar"] {background:#f0dce7!important;}
[data-testid="stProgress"] [role="progressbar"] > div {background:#b77496!important;}

@media(max-width:640px) {
  [data-testid="stAppViewContainer"] .block-container {padding:2.2rem 1rem 1.6rem;}
  .mobility-brand h1 {font-size:1.12rem;}
  .brand-mark {width:35px;height:35px;font-size:21px;}
  .demo-tag {padding:5px 7px;font-size:.68rem;}
  [data-testid="stTabs"] [role="tablist"] {gap:16px;}
  [data-testid="stMetricValue"] {font-size:1.45rem;}
}
</style>
""", unsafe_allow_html=True)


def simulate(lot_id, action, adjustment=None, note=""):
    try:
        lot = apply_event(lot_id, action, adjustment, note)
        st.session_state["notice"] = (
            "success", f"{action.title()} recorded for {lot.name}. "
            f"{lot.available} spaces available."
        )
    except (ParkingError, sqlite3.Error) as exc:
        st.session_state["notice"] = ("error", str(exc))


def card(lot, selected):
    chosen = lot.id == selected.id
    key = f"lot_card_selected_{lot.id}" if chosen else f"lot_card_{lot.id}"
    full = lot.available == 0
    with st.container(border=True, key=key):
        st.markdown(f"""
<div class="lot-summary">
  <div class="lot-left">
    <div class="lot-symbol">P</div>
    <div>
      <div class="lot-title">{escape(lot.name)}</div>
      <div class="lot-zone">{escape(lot.zone)}</div>
    </div>
  </div>
  <div class="lot-availability">
    <div class="lot-num {'is-full' if full else ''}">{lot.available}</div>
    <div class="lot-units">spaces available</div>
  </div>
</div>
<div class="lot-meta">
  <span class="status-pill {'full' if full else 'available'}">● {escape(lot.status)}</span>
  <span>{lot.occupied}/{lot.capacity} occupied</span>
</div>
""", unsafe_allow_html=True)
        st.markdown(f'<div role="progressbar" aria-label="Occupancy" aria-valuenow="{lot.utilization:.1f}" aria-valuemin="0" aria-valuemax="100" style="height:6px;background:#eedde6;border-radius:6px;overflow:hidden"><div style="width:{lot.utilization:.1f}%;height:100%;background:#b77496;border-radius:6px"></div></div>', unsafe_allow_html=True)
        st.button("Selected area" if chosen else "View area", key=f"view_{lot.id}",
                  on_click=lambda i=lot.id: st.session_state.update(selected_lot=i),
                  disabled=chosen, width="stretch")


def parking_map(lots, selected, visible):
    """Raster street tiles avoid reliance on WebGL; marker-only fallback works offline."""
    visible_ids = {lot.id for lot in visible}
    points = [
        {"name": lot.name, "zone": lot.zone, "lat": lot.lat, "lon": lot.lon,
         "available": lot.available, "capacity": lot.capacity,
         "selected": lot.id == selected.id}
        for lot in lots if lot.id in visible_ids or lot.id == selected.id
    ]
    # The schematic is deliberately labeled: it is not a road map.
    min_lat, max_lat = min(l.lat for l in lots), max(l.lat for l in lots)
    min_lon, max_lon = min(l.lon for l in lots), max(l.lon for l in lots)
    fallback = []
    for p in points:
        x = 19 + 62 * (p["lon"] - min_lon) / max(max_lon - min_lon, 0.00001)
        y = 18 + 60 * (max_lat - p["lat"]) / max(max_lat - min_lat, 0.00001)
        cls = "full" if p["available"] == 0 else "available"
        if p["selected"]:
            cls += " selected"
        fallback.append(
            f'<div class="schematic-pin" style="left:{x:.2f}%;top:{y:.2f}%">'
            f'<span class="marker {cls}">{p["available"]}</span>'
            f'<span class="pin-label">{escape(p["name"])}</span></div>'
        )
    html = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
 onerror="this.onerror=null;this.href='https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.css'">
<style>
html,body{margin:0;height:100%;font:13px -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:#30282d;}
#wrap{position:relative;height:420px;border:1px solid #eadde4;border-radius:14px;overflow:hidden;box-sizing:border-box;background:#f3edf0;}
#map{height:100%;width:100%;background:#f3edf0;display:none;}
#fallback{position:absolute;inset:0;background:linear-gradient(0deg,transparent 95%,#eadfe5 95%) 0 0/36px 36px,linear-gradient(90deg,transparent 95%,#eadfe5 95%) 0 0/36px 36px,#faf5f8;}
#fallback-title{position:absolute;left:12px;top:12px;color:#685561;background:#fff;padding:8px 10px;border-radius:6px;z-index:2;font-size:12px;}
.schematic-pin{position:absolute;transform:translate(-50%,-50%);text-align:center;white-space:nowrap;}
.marker{display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;width:38px;height:38px;background:#a64e76;color:white;border:2px solid white;border-radius:50%;font-weight:700;font-size:15px;box-shadow:0 2px 6px #6b435844;}
.marker.full{background:#776c74;}
.marker.selected{border:3px solid #572e42;width:42px;height:42px;}
.pin-label{display:block;color:#432b38;font-size:11px;font-weight:600;background:#ffffffdd;border-radius:4px;padding:3px 5px;margin-top:3px;}
.leaflet-div-icon{background:transparent!important;border:0!important;}
.leaflet-control-zoom a{color:#66354f!important;background:#fff!important;}
.leaflet-popup-content-wrapper,.leaflet-popup-tip{background:#fffafc;color:#30282d;}
.leaflet-popup-content{line-height:1.45;}
#tile-note{display:none;position:absolute;z-index:1000;bottom:25px;left:10px;right:10px;padding:7px 10px;background:#fff8fbdc;border:1px solid #e3d1dc;border-radius:7px;color:#6c485e;font-size:12px;}
</style></head>
<body>
<div id="wrap">
<div id="fallback"><span id="fallback-title">Loading street map… · simulated positions</span>__FALLBACK__</div>
<div id="map" aria-label="Campus parking map"></div>
<div id="tile-note">Street tiles are unavailable. Parking markers are still visible.</div>
</div>
<script>
const points=__POINTS__;
const center=__CENTER__;
let done=false;
const fallbackTitle=document.getElementById('fallback-title');
function loadScript(src,success,fail){
  const script=document.createElement('script');
  script.src=src;script.onload=success;script.onerror=fail;
  document.head.appendChild(script);
}
function showFallback(){
  fallbackTitle.textContent='Street map unavailable · schematic lot positions';
}
function init(){
  if(done)return; done=true;
  try {
    if(!window.L){showFallback();return;}
    const mapElement=document.getElementById('map');
    mapElement.style.display='block';
    const map=L.map(mapElement,{scrollWheelZoom:false,zoomControl:true}).setView(center,16);
    const tile=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{
      maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors'
    }).addTo(map);
    let tileOK=false, errors=0;
    const note=document.getElementById('tile-note');
    tile.on('tileload',()=>{tileOK=true;note.style.display='none';});
    tile.on('tileerror',()=>{errors++;if(!tileOK && errors>=2)note.style.display='block';});
    setTimeout(()=>{if(!tileOK)note.style.display='block';},6000);
    points.forEach(p=>{
      const d=document.createElement('div');
      const count=document.createElement('span');
      count.className='marker '+(p.available===0?'full':'available')+(p.selected?' selected':'');
      count.textContent=String(p.available);
      d.appendChild(count);
      const label=document.createElement('span');
      label.className='pin-label';label.textContent=p.name;d.appendChild(label);
      const icon=L.divIcon({className:'leaflet-div-icon',html:d,iconSize:[100,60],iconAnchor:[50,20]});
      const marker=L.marker([p.lat,p.lon],{icon:icon,zIndexOffset:p.selected?1000:0}).addTo(map);
      const info=document.createElement('div'), title=document.createElement('strong');
      title.textContent=p.name;info.appendChild(title);info.appendChild(document.createElement('br'));
      info.appendChild(document.createTextNode(p.available+' of '+p.capacity+' spaces available'));
      marker.bindPopup(info);
    });
    if(points.length>1){
      map.fitBounds(points.map(p=>[p.lat,p.lon]),{padding:[47,47],maxZoom:17});
    }
    document.getElementById('fallback').style.display='none';
    setTimeout(()=>map.invalidateSize(),100);
  } catch(err){
    document.getElementById('map').style.display='none';showFallback();
  }
}
loadScript('https://unpkg.com/leaflet@1.9.4/dist/leaflet.js',init,()=> {
  loadScript('https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.js',init,showFallback);
});
setTimeout(()=>{if(!done)showFallback();},8000);
</script></body></html>"""
    # JSON protects the script from unexpected strings; database names are local sample data.
    safe_json = json.dumps(points, ensure_ascii=True).replace("<", "\\u003c")
    center = [(min_lat + max_lat) / 2, (min_lon + max_lon) / 2]
    html = (html.replace("__FALLBACK__", "".join(fallback))
                .replace("__POINTS__", safe_json)
                .replace("__CENTER__", json.dumps(center)))
    if hasattr(st, "iframe"):
        st.iframe(html, height=422, width="stretch", alt="Campus parking map")
    else:
        from streamlit.components.v1 import html as component_html
        component_html(html, height=422)
    st.markdown("""
<div class="map-legend">
  <span><span class="legend-dot" style="background:#a64e76"></span>Available</span>
  <span><span class="legend-dot" style="background:#776c74"></span>Full</span>
  <span>Marker number = spaces available</span>
</div>
<div class="map-note">Simulated parking locations · Tap a marker for details.</div>
""", unsafe_allow_html=True)

init_db()
lots = get_lots()
lot_by_id = {lot.id: lot for lot in lots}
if "selected_lot" not in st.session_state:
    st.session_state.selected_lot = lots[0].id

st.markdown("""
<div class="mobility-header">
  <div class="mobility-brand">
    <div class="brand-mark">P</div>
    <div><h1>Campus Smart Parking</h1><p>National Taiwan University</p></div>
  </div>
  <span class="demo-tag">Simulation</span>
</div>
""", unsafe_allow_html=True)

notice = st.session_state.pop("notice", None)
if notice:
    getattr(st, notice[0])(notice[1])

capacity = sum(lot.capacity for lot in lots)
occupied = sum(lot.occupied for lot in lots)
a,b,c,d = st.columns(4)
a.metric("Spaces available", capacity-occupied)
b.metric("Total spaces", capacity)
c.metric("Occupied", occupied)
d.metric("Utilization", f"{100*occupied/capacity:.1f}%")

dashboard, simulator, history = st.tabs(["Find parking", "Vehicle simulator", "Event history"])

with dashboard:
    st.subheader("Find a parking space")
    left,middle,right = st.columns([2,1,1])
    query = left.text_input("Search parking areas", placeholder="Search a parking area or campus zone")
    status = middle.selectbox("Status", ["All","Available","Full"])
    sort = right.selectbox("Sort by", ["Name","Most available","Nearest to selected"])
    selected_id = st.session_state.selected_lot
    selected = lot_by_id[selected_id]
    visible = filter_lots(lots, query, status)
    if sort == "Most available":
        visible.sort(key=lambda lot: (-lot.available, lot.name))
    elif sort == "Nearest to selected":
        visible.sort(key=lambda lot: (distance_m(selected,lot), lot.name))
    else:
        visible.sort(key=lambda lot: lot.name)

    map_col, list_col = st.columns([1.55, 1], gap="large")
    with map_col:
        parking_map(lots, selected, visible)
        with st.container(border=True, key="picked_detail"):
            st.subheader(selected.name)
            st.caption(f"{selected.zone} · Updated {selected.updated_at.replace('T',' ')[:19]} (Taipei)")
            if selected.available == 0:
                st.warning("This area is full. Try one of the nearby areas with free spaces.")
                alternatives = recommend_lots(lots, selected)
                if alternatives:
                    st.caption("Nearby alternatives · approximate straight-line distance")
                    for lot in alternatives:
                        c1,c2=st.columns([3,1])
                        c1.markdown(f"**{escape(lot.name)}** · {lot.available} spaces · {round(distance_m(selected,lot))} m")
                        c2.button("View", key=f"alternative_{lot.id}",
                                  on_click=lambda i=lot.id: st.session_state.update(selected_lot=i))
                else:
                    st.error("All parking areas are currently full.")
            else:
                st.markdown(
                    f'<div class="parking-notice parking-notice-success" role="status">'
                    f'{selected.available} of {selected.capacity} spaces are currently available.</div>',
                    unsafe_allow_html=True,
                )
    with list_col:
        st.subheader("Parking areas")
        st.caption(f"{len(visible)} of {len(lots)} areas")
        if not visible:
            st.warning("No areas match your search and filters.")
        for lot in visible:
            card(lot,selected)
        st.caption("All locations and availability are simulated; selecting an area does not reserve a space.")

with simulator:
    st.subheader("Simulate vehicle movements")
    st.caption("Demonstration controls — not an official administrator portal.")
    sim_id = st.selectbox("Parking area to simulate", list(lot_by_id),
                          format_func=lambda i: lot_by_id[i].name, key="sim_lot")
    lot = lot_by_id[sim_id]
    m1,m2,m3=st.columns(3)
    m1.metric("Capacity",lot.capacity)
    m2.metric("Occupied",lot.occupied)
    m3.metric("Available",lot.available)
    st.progress(lot.occupied/lot.capacity,text=f"{lot.utilization:.1f}% occupied")
    note=st.text_input("Event note (optional)",placeholder="Example: class demonstration")
    col1,col2=st.columns(2)
    col1.button("Vehicle entry  +1",type="primary",width="stretch",
                on_click=simulate,args=(sim_id,"ENTRY",None,note))
    col2.button("Vehicle exit  −1",width="stretch",
                on_click=simulate,args=(sim_id,"EXIT",None,note))
    st.caption("Entry and exit stay clickable to demonstrate invalid full/empty actions.")
    st.divider()
    st.subheader("Manual occupancy adjustment")
    with st.form("adjust_form"):
        target=st.number_input("New occupied-space count",value=lot.occupied,step=1,key=f"adjust_{lot.id}")
        reason=st.text_input("Reason (optional)",placeholder="Example: set up full-lot test")
        submitted=st.form_submit_button("Save adjustment")
    if submitted:
        simulate(sim_id,"ADJUST",int(target),reason)
        st.rerun()

with history:
    st.subheader("Parking event history")
    events=get_events()
    if not events:
        st.markdown(
            '<div class="parking-notice parking-notice-info" role="status">'
            'No events yet. Simulate an entry or exit to see it here.</div>',
            unsafe_allow_html=True,
        )
    else:
        event_area=st.selectbox("Filter by parking area",["All"]+[lot.name for lot in lots])
        event_action=st.selectbox("Filter by action",["All","ENTRY","EXIT","ADJUST"])
        shown=[event for event in events
               if (event_area=="All" or event["parking_area"]==event_area)
               and (event_action=="All" or event["action"]==event_action)]
        if shown:
            st.dataframe(shown,hide_index=True,width="stretch")
            output=io.StringIO()
            writer=csv.DictWriter(output,fieldnames=list(shown[0]))
            writer.writeheader()
            writer.writerows(shown)
            st.download_button("Export filtered events (CSV)",output.getvalue(),
                               file_name="parking_events.csv",mime="text/csv")
        else:
            st.warning("No events match the selected filters.")
        st.caption("Taipei time (UTC+8). Invalid actions are not recorded as successful events.")

st.divider()
st.caption("Educational prototype · Python + Streamlit + SQLite")
