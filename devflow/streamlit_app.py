"""DevFlow Streamlit playground (free Streamlit Cloud demo).

Two modes:
- Demo mode (default): in-session sample users/products — no backend needed.
- Live mode: set API_BASE_URL to a deployed backend (same env that the
  Terraform/ECS deployment produces) and enter the API key in the sidebar;
  calls then go to the real FastAPI services.

Run: streamlit run streamlit_app.py
"""
import os

import httpx
import streamlit as st

API_BASE_URL = os.environ.get("API_BASE_URL", "").rstrip("/")

st.set_page_config(page_title="DevFlow Playground", layout="wide")
st.title("🚀 DevFlow Playground")
st.caption(
    "Users & products demo. In demo mode data lives only in this session; "
    "set API_BASE_URL to a deployed backend for live mode."
)

if "users" not in st.session_state:
    st.session_state.users = [
        {"id": 1, "username": "alice", "email": "alice@example.com", "is_active": True},
        {"id": 2, "username": "bob", "email": "bob@example.com", "is_active": True},
        {"id": 3, "username": "carol", "email": "carol@example.com", "is_active": False},
    ]
    st.session_state.products = [
        {"id": 1, "name": "Widget Pro", "sku": "WGT-001", "price": 29.99, "stock": 100, "category": "widgets"},
        {"id": 2, "name": "Gadget Mini", "sku": "GDG-002", "price": 9.99, "stock": 0, "category": "gadgets"},
    ]

api_key = st.sidebar.text_input("API key (live mode only)", type="password")
live = bool(API_BASE_URL)


def api(method, path, **kw):
    headers = {"X-API-Key": api_key} if api_key else {}
    try:
        resp = httpx.request(method, f"{API_BASE_URL}{path}", headers=headers, timeout=15, **kw)
        resp.raise_for_status()
        return resp.json() if resp.content else {}
    except Exception as exc:  # noqa: BLE001 - demo fallback is handled by caller
        st.warning(f"Live API unavailable ({exc}); showing demo data.")
        return None


tab_overview, tab_users, tab_products = st.tabs(["Overview", "Users", "Products"])

with tab_overview:
    if live:
        overview = api("GET", "/api/analytics/overview") or {}
        total = overview.get("total_comments", len(st.session_state.users))
    else:
        total = len([u for u in st.session_state.users if u["is_active"]])
    c1, c2, c3 = st.columns(3)
    c1.metric("Active users", total)
    c2.metric("Products", len(st.session_state.products))
    c3.metric("Out of stock", sum(1 for p in st.session_state.products if p["stock"] == 0))
    st.info("Live mode" if live else "Demo mode — in-session sample data.")

with tab_users:
    st.dataframe(st.session_state.users, width="stretch")
    with st.form("add_user"):
        username = st.text_input("Username")
        email = st.text_input("Email")
        if st.form_submit_button("Add user"):
            if live:
                created = api("POST", "/api/v1/users", json={"username": username, "email": email})
                if created:
                    st.session_state.users.append(created)
                    st.rerun()
            else:
                st.session_state.users.append({
                    "id": max((u["id"] for u in st.session_state.users), default=0) + 1,
                    "username": username, "email": email, "is_active": True,
                })
                st.rerun()

with tab_products:
    st.dataframe(st.session_state.products, width="stretch")
    sku = st.selectbox("Product", [p["sku"] for p in st.session_state.products])
    delta = st.number_input("Stock delta", value=10, step=1)
    if st.button("Adjust stock"):
        for p in st.session_state.products:
            if p["sku"] == sku:
                p["stock"] = max(0, p["stock"] + int(delta))
        st.rerun()
