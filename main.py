import sqlite3
import pandas as pd
import streamlit as st

DB_PATH = "subscriptions.db"

st.markdown(
    """
    <style>
    .stTextInput input {
        .stTextInput input,
        .stDateInput input,
        .stNumberInput input,
        .stTextArea textarea,
        .stSelectBox div,
        div[data-baseweb="select"] span,
        div[data-baseweb="select"] input {
        color: #000000 !important; /* Change to your desired text color */
        font-size: 16px; /* Optional: adjust font size */
    }
    </style>
    """,
    unsafe_allow_html=True
)

def get_connection():
    return sqlite3.connect(DB_PATH)

def init_db():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS subs (
                name TEXT NOT NULL,
                cost REAL NOT NULL,
                category TEXT NOT NULL,
                renew_date TEXT NOT NULL,
                duration TEXT NOT NULL
            )
            """
        )
        conn.commit()

def load_data():
    with get_connection() as conn:
        return pd.read_sql("SELECT rowid, * FROM subs", conn)

def add_subscription(data):
    df = pd.DataFrame([data])
    with get_connection() as conn:
        df.to_sql("subs", conn, if_exists="append", index=False)

def update_subscription(row_id, data):
    with get_connection() as conn:
        conn.execute(
            "UPDATE subs SET name=?, cost=?, category=?, renew_date=?, duration=? WHERE rowid=?",
            (
                data["name"],
                data["cost"],
                data["category"],
                data["renew_date"],
                data["duration"],
                row_id,
            ),
        )
        conn.commit()

def delete_subscription(row_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM subs WHERE rowid=?", (row_id,))
        conn.commit()

def highlight_upcoming(df):
    if df.empty:
        return df.style

    date_col = "renew_date" if "renew_date" in df.columns else "Date"
    today = pd.Timestamp.today().normalize()
    renew_dates = pd.to_datetime(df[date_col], errors="coerce")
    days_to = (renew_dates - today).dt.days
    mask = (days_to >= 0) & (days_to < 30)
    styles = pd.DataFrame("", index=df.index, columns=df.columns)
    styles.loc[mask, :] = "color: red; font-weight: 700;"
    return df.style.apply(lambda _: styles, axis=None)

def main():
    st.set_page_config(page_title="SubTracker Pro", layout="wide")
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #F0ECEB;
        }
        .stApp, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
        .stApp p, .stApp label, .stApp .stMarkdown, .stApp .stText,
        .stApp .stSubheader, .stApp .stHeader, .stApp .stCaption {
            color: #000000 !important;
        }
        .stButton > button,
        .stButton > button span,
        .stButton > button p,
        div[data-testid="stFormSubmitButton"] button,
        div[data-testid="stFormSubmitButton"] button span,
        div[data-testid="stFormSubmitButton"] button p {
            color: #ffffff !important;
            background-color: #0D0C0C !important;
            border-color: #0D0C0C !important;
        }
        .stButton > button:hover,
        .stButton > button:active,
        .stButton > button:focus,
        div[data-testid="stFormSubmitButton"] button:hover,
        div[data-testid="stFormSubmitButton"] button:active,
        div[data-testid="stFormSubmitButton"] button:focus {
            color: #ffffff !important;
            background-color: #1A1919 !important;
            border-color: #1A1919 !important;
        }
        .stTextInput input,
        .stTextInput div[data-baseweb="input"] input,
        div[data-baseweb="input"] input,
        .stNumberInput input,
        .stDateInput input,
        .stTextArea textarea,
        div[data-baseweb="select"] span,
        div[data-baseweb="select"] input,
        div[data-baseweb="select"] div {
            color: #000000 !important;
        }
        .stTextInput input::placeholder,
        .stTextInput div[data-baseweb="input"] input::placeholder,
        div[data-baseweb="input"] input::placeholder,
        .stNumberInput input::placeholder,
        .stTextArea textarea::placeholder {
            color: #5f5f5f !important;
            opacity: 1 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.title("SubTracker Pro")

    init_db()
    df = load_data()

    categories = ["Entertainment", "Productivity", "Utilities", "Computers", "Health"]
    frequencies = ["Monthly", "Annual"]
    selections = df["rowid"].astype(str).tolist()

    if "selected_row_id" not in st.session_state:
        st.session_state.selected_row_id = None

    if selections:
        selection_label = st.selectbox(
            "Selected subscription ID",
            options=[""] + selections,
            index=selections.index(str(st.session_state.selected_row_id)) + 1
            if st.session_state.selected_row_id in df["rowid"].tolist()
            else 0,
        )
        st.session_state.selected_row_id = int(selection_label) if selection_label else None
    else:
        st.selectbox("Selected subscription ID", options=[""], index=0)
        st.session_state.selected_row_id = None

    selected_row = (
        df[df["rowid"] == st.session_state.selected_row_id].iloc[0]
        if st.session_state.selected_row_id in df["rowid"].tolist()
        else None
    )

    with st.form("subscription_form", clear_on_submit=False):
        name = st.text_input(
            "Name",
            value=selected_row["name"] if selected_row is not None else "",
            placeholder="Service Name (e.g. Netflix)",
        )
        cost = st.number_input(
            "Cost",
            min_value=0.0,
            max_value=9999.99,
            value=float(selected_row["cost"]) if selected_row is not None else 0.0,
            step=0.01,
        )
        category = st.selectbox(
            "Category",
            options=categories,
            index=categories.index(selected_row["category"])
            if selected_row is not None and selected_row["category"] in categories
            else 0,
        )
        renew_date = st.date_input(
            "Renew Date",
            value=pd.to_datetime(selected_row["renew_date"]).date()
            if selected_row is not None
            else pd.Timestamp.today().date(),
        )
        duration = st.selectbox(
            "Frequency",
            options=frequencies,
            index=frequencies.index(selected_row["duration"])
            if selected_row is not None and selected_row["duration"] in frequencies
            else 0,
        )
        col_add, col_update, col_delete = st.columns(3)
        with col_add:
            add_clicked = st.form_submit_button("Add Subscription")
        with col_update:
            update_clicked = st.form_submit_button("Update Selected")
        with col_delete:
            delete_clicked = st.form_submit_button("Delete Selected")

    if add_clicked:
        add_subscription(
            {
                "name": name.strip(),
                "cost": cost,
                "category": category,
                "renew_date": pd.Timestamp(renew_date).strftime("%Y-%m-%d"),
                "duration": duration,
            }
        )
        st.success("Subscription added")
        st.rerun()

    if update_clicked:
        if st.session_state.selected_row_id is None:
            st.warning("Select a subscription to update")
        else:
            update_subscription(
                st.session_state.selected_row_id,
                {
                    "name": name.strip(),
                    "cost": cost,
                    "category": category,
                    "renew_date": pd.Timestamp(renew_date).strftime("%Y-%m-%d"),
                    "duration": duration,
                },
            )
            st.success("Subscription updated")
            st.rerun()

    if delete_clicked:
        if st.session_state.selected_row_id is None:
            st.warning("Select a subscription to delete")
        else:
            delete_subscription(st.session_state.selected_row_id)
            st.session_state.selected_row_id = None
            st.success("Subscription deleted")
            st.rerun()

    st.subheader("Subscriptions")
    if df.empty:
        st.info("No subscriptions found yet.")
    else:
        display_df = df.rename(
            columns={
                "rowid": "ID",
                "name": "Name",
                "cost": "Cost",
                "category": "Category",
                "renew_date": "Date",
                "duration": "Freq",
            }
        )
        display_df["Cost"] = display_df["Cost"].map(lambda value: f"{value:.2f}")
        st.dataframe(highlight_upcoming(display_df), width="stretch")

if __name__ == "__main__":
    main()
