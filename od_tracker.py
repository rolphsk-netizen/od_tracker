import streamlit as st
import dropbox
import json
import uuid
import pandas as pd
import plotly.express as px
from datetime import date, datetime
from dropbox.exceptions import ApiError

st.set_page_config(page_title="OD Engagement Tracker", layout="wide")

# ==========================================
# 1. CONFIGURATION & OPTIONS
# ==========================================
TEAM_MEMBERS = [ "Chris", "Dyan", "Libby", "Michele", "Molly", "Scott", ]

STATUS_OPTIONS = ["Requested", "In Process", "Completed"]
CATEGORY_OPTIONS = [
    "Change Management", "Management and Leadership Development",
    "Performance Management", "Organizational Culture",
    "Strategic Planning", "Team and Organizational Effectiveness", "Other"
]
REQUEST_TYPE_OPTIONS = [
    "Directly to Consultant", "From ST Director or TCDev Manager",
    "From HRO", "TDRequest email"
]
CONSULT_TYPE_OPTIONS = ["CD", "OD"]


# Helper function to get index for edit forms safely
def get_index(options_list, value):
    return options_list.index(value) if value in options_list else 0


# ==========================================
# 2. DROPBOX DATABASE FUNCTIONS
# ==========================================
@st.cache_resource
def get_dropbox_client():
    return dropbox.Dropbox(
        app_key=st.secrets["DROPBOX_APP_KEY"],
        app_secret=st.secrets["DROPBOX_APP_SECRET"],
        oauth2_refresh_token=st.secrets["DROPBOX_REFRESH_TOKEN"]
    )


def load_engagements(username, dbx):
    file_path = f"/od_engagements/{username.lower()}.json"
    try:
        metadata, response = dbx.files_download(file_path)
        return json.loads(response.content)
    except ApiError as e:
        if e.error.is_path() and e.error.get_path().is_not_found():
            return []
        else:
            return []


def save_engagements(username, data, dbx):
    file_path = f"/od_engagements/{username.lower()}.json"
    json_data = json.dumps(data).encode('utf-8')
    dbx.files_upload(json_data, file_path, mode=dropbox.files.WriteMode.overwrite)


def load_all_team_data(dbx):
    """Pulls everyone's data and combines it into one Pandas DataFrame."""
    all_records = []
    for member in TEAM_MEMBERS:
        user_data = load_engagements(member, dbx)
        for record in user_data:
            record["Consultant"] = member  # Tag each record with the owner's name
        all_records.extend(user_data)
    return pd.DataFrame(all_records)


dbx = get_dropbox_client()

# ==========================================
# 3. SIDEBAR NAVIGATION
# ==========================================
st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to:", ["👤 Individual Tracker", "📈 Team Dashboard"])
st.sidebar.divider()

# =====================================================================
# PAGE 1: INDIVIDUAL TRACKER
# =====================================================================
if page == "👤 Individual Tracker":
    st.title("📊 OD Engagement Tracker")

    selected_user = st.selectbox("👤 Consultant", TEAM_MEMBERS)
    user_data = load_engagements(selected_user, dbx)

    st.divider()

    # --- NEW: CONSULTANT SPECIFIC CHARTS ---
    user_df = pd.DataFrame(user_data)
    if not user_df.empty:
        st.subheader(f"📈 {selected_user}'s Portfolio Metrics")

        # Replaced columns with Tabs to give charts 100% width
        chart_tab1, chart_tab2 = st.tabs(["📊 By Client Area", "📊 By OD Service Category"])

        with chart_tab1:
            client_area_df = user_df[user_df["client_area"] != ""]

            if not client_area_df.empty:
                client_area_counts = (
                    client_area_df["client_area"]
                    .value_counts()
                    .rename_axis("Client Area")
                    .reset_index(name="Engagements")
                    .sort_values("Engagements", ascending=True)
                )

                fig_client_area = px.bar(
                    client_area_counts,
                    x="Engagements",
                    y="Client Area",
                    orientation="h",
                    text="Engagements",
                    color="Client Area",
                )

                fig_client_area.update_layout(
                    height=max(400, 42 * len(client_area_counts) + 100),
                    margin=dict(t=30, b=40, l=20, r=40),
                    showlegend=False,
                    xaxis_title="Number of Engagements",
                    yaxis_title=None,
                )

                fig_client_area.update_traces(
                    textposition="outside",
                    cliponaxis=False,
                )

                st.plotly_chart(fig_client_area, use_container_width=True)

            else:
                st.info("No client areas specified yet.")

        with chart_tab2:
            service_cat_df = user_df[user_df['service_category'] != ""]
            if not service_cat_df.empty:
                fig_service = px.pie(service_cat_df, names='service_category', hole=0.4)

                # ADDED HEIGHT AND MARGIN HERE
            with chart_tab2:
                service_cat_df = user_df[user_df["service_category"] != ""]

                if not service_cat_df.empty:
                    service_counts = (
                        service_cat_df["service_category"]
                        .value_counts()
                        .rename_axis("Service Category")
                        .reset_index(name="Engagements")
                        .sort_values("Engagements", ascending=True)
                    )

                    fig_service = px.bar(
                        service_counts,
                        x="Engagements",
                        y="Service Category",
                        orientation="h",
                        text="Engagements",
                        color="Service Category",
                    )

                    fig_service.update_layout(
                        height=max(400, 42 * len(service_counts) + 100),
                        margin=dict(t=30, b=40, l=20, r=40),
                        showlegend=False,
                        xaxis_title="Number of Engagements",
                        yaxis_title=None,
                    )

                    fig_service.update_traces(
                        textposition="outside",
                        cliponaxis=False,
                    )

                    st.plotly_chart(fig_service, use_container_width=True)

                else:
                    st.info("No service categories specified yet.")

            st.divider()

    # --- ADD NEW ENGAGEMENT FORM ---
    with st.expander("➕ Log a New Engagement", expanded=False):
        with st.form("new_engagement_form", clear_on_submit=True):
            st.subheader("Engagement Details")
            col1, col2, col3 = st.columns(3)
            with col1:
                update_date = st.date_input("Update Date", date.today())
                status = st.selectbox("Status", STATUS_OPTIONS)
                client = st.text_input("Client")
                client_area = st.text_input("Client Area")
            with col2:
                client_contact = st.text_input("Client Contact Name")
                client_contact_title = st.text_input("Client Contact Title")
                hro = st.text_input("HRO")
            with col3:
                consult_type = st.selectbox("Consult Type", CONSULT_TYPE_OPTIONS)
                service_category = st.selectbox("OD Service Category", CATEGORY_OPTIONS)
                request_type = st.selectbox("Request Type", REQUEST_TYPE_OPTIONS)

            details = st.text_area("Details of Engagement", height=100)
            submitted = st.form_submit_button("Save Engagement", type="primary")

            if submitted:
                if not client:
                    st.error("Please enter a Client name.")
                else:
                    new_record = {
                        "id": str(uuid.uuid4()),
                        "update_date": update_date.strftime("%Y-%m-%d"),
                        "status": status, "client": client,
                        "client_contact": client_contact, "client_contact_title": client_contact_title,
                        "client_area": client_area, "service_category": service_category,
                        "request_type": request_type, "consult_type": consult_type,
                        "hro": hro, "details": details
                    }
                    user_data.append(new_record)
                    save_engagements(selected_user, user_data, dbx)
                    st.success("Engagement logged successfully!")
                    st.rerun()

    # --- BULK IMPORT EXISTING DATA ---
    with st.expander("📥 Import Existing Data (CSV)", expanded=False):
        st.markdown("Got existing data? Download the template, fill it out, and upload it here.")
        template_df = pd.DataFrame(columns=[
            "Update Date", "Status", "Client", "Client Contact Name",
            "Client Contact Title", "Client Area", "OD Service Category",
            "Request Type", "Consult Type", "HRO", "Details"
        ])
        st.download_button("⬇️ Download CSV Template", data=template_df.to_csv(index=False).encode('utf-8'),
                           file_name="od_engagement_template.csv", mime="text/csv")
        st.divider()
        uploaded_file = st.file_uploader("Upload your filled CSV file", type=["csv"])

        if uploaded_file is not None:
            if st.button("Process Import", type="primary"):
                try:
                    try:
                        df = pd.read_csv(uploaded_file).fillna("")
                    except UnicodeDecodeError:
                        df = pd.read_csv(uploaded_file, encoding="mac_roman").fillna("")

                    imported_count = 0
                    for index, row in df.iterrows():
                        if str(row.get("Client", "")).strip() == "": continue
                        new_record = {
                            "id": str(uuid.uuid4()),
                            "update_date": str(row.get("Update Date", date.today().strftime("%Y-%m-%d"))),
                            "status": str(row.get("Status", "Requested")), "client": str(row.get("Client", "Unknown")),
                            "client_contact": str(row.get("Client Contact Name", "")),
                            "client_contact_title": str(row.get("Client Contact Title", "")),
                            "client_area": str(row.get("Client Area", "")),
                            "service_category": str(row.get("OD Service Category", "Other")),
                            "request_type": str(row.get("Request Type", "")),
                            "consult_type": str(row.get("Consult Type", "")),
                            "hro": str(row.get("HRO", "")), "details": str(row.get("Details", ""))
                        }
                        user_data.append(new_record)
                        imported_count += 1
                    save_engagements(selected_user, user_data, dbx)
                    st.success(f"Successfully imported {imported_count} engagements!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error reading the file: {e}")

    # --- DISPLAY CURRENT ENGAGEMENTS (With Inline Edit) ---
    st.subheader(f"📂 {selected_user}'s Active Engagements")

    if not user_data:
        st.info("No engagements logged yet.")
    else:
        sort_col1, sort_col2, _ = st.columns([2, 2, 4])
        with sort_col1:
            sort_field = st.selectbox("Sort by:",
                                      ["Update Date", "Client", "Status", "OD Service Category", "Client Area",
                                       "Consult Type", "HRO"])
        with sort_col2:
            sort_order = st.radio("Order:", ["Ascending", "Descending"], horizontal=True,
                                  index=1 if sort_field == "Update Date" else 0)

        field_mapping = {
            "Update Date": "update_date", "Client": "client", "Status": "status",
            "OD Service Category": "service_category", "Client Area": "client_area",
            "Consult Type": "consult_type", "HRO": "hro"
        }

        user_data.sort(key=lambda x: str(x.get(field_mapping[sort_field], "")).lower(),
                       reverse=(sort_order == "Descending"))
        st.write("")

        # Loop through engagements
        for i, engagement in enumerate(user_data):
            status_icon = "🟢" if engagement['status'] == "Completed" else "🟡" if engagement[
                                                                                     'status'] == "In Process" else "🔵"

            with st.expander(
                    f"{status_icon} **{engagement['client']}** — {engagement.get('service_category', '')} (Updated: {engagement.get('update_date', '')})"):

                # Check if this specific engagement is currently in "Edit Mode"
                edit_key = f"edit_mode_{engagement['id']}"

                if st.session_state.get(edit_key, False):
                    # --- EDIT MODE VIEW ---
                    with st.form(key=f"edit_form_{engagement['id']}"):
                        st.markdown(f"### 📝 Editing: {engagement['client']}")

                        try:
                            current_date = datetime.strptime(engagement.get('update_date', ''), "%Y-%m-%d").date()
                        except ValueError:
                            current_date = date.today()

                        e_col1, e_col2, e_col3 = st.columns(3)
                        with e_col1:
                            e_date = st.date_input("Update Date", value=current_date)
                            e_status = st.selectbox("Status", STATUS_OPTIONS,
                                                    index=get_index(STATUS_OPTIONS, engagement.get('status')))
                            e_client = st.text_input("Client", value=engagement.get('client', ''))
                            e_area = st.text_input("Client Area", value=engagement.get('client_area', ''))
                        with e_col2:
                            e_contact = st.text_input("Client Contact Name", value=engagement.get('client_contact', ''))
                            e_title = st.text_input("Client Contact Title",
                                                    value=engagement.get('client_contact_title', ''))
                            e_hro = st.text_input("HRO", value=engagement.get('hro', ''))
                        with e_col3:
                            e_ctype = st.selectbox("Consult Type", CONSULT_TYPE_OPTIONS,
                                                   index=get_index(CONSULT_TYPE_OPTIONS,
                                                                   engagement.get('consult_type')))
                            e_cat = st.selectbox("OD Service Category", CATEGORY_OPTIONS,
                                                 index=get_index(CATEGORY_OPTIONS, engagement.get('service_category')))
                            e_rtype = st.selectbox("Request Type", REQUEST_TYPE_OPTIONS,
                                                   index=get_index(REQUEST_TYPE_OPTIONS,
                                                                   engagement.get('request_type')))

                        e_details = st.text_area("Details", value=engagement.get('details', ''), height=100)

                        save_btn, cancel_btn = st.columns([1, 4])
                        if save_btn.form_submit_button("💾 Save Changes", type="primary"):
                            user_data[i].update({
                                "update_date": e_date.strftime("%Y-%m-%d"), "status": e_status, "client": e_client,
                                "client_contact": e_contact, "client_contact_title": e_title, "client_area": e_area,
                                "service_category": e_cat, "request_type": e_rtype, "consult_type": e_ctype,
                                "hro": e_hro, "details": e_details
                            })
                            save_engagements(selected_user, user_data, dbx)
                            st.session_state[edit_key] = False  # Turn off edit mode
                            st.rerun()

                        elif cancel_btn.form_submit_button("❌ Cancel"):
                            st.session_state[edit_key] = False  # Turn off edit mode
                            st.rerun()
                else:
                    # --- NORMAL DISPLAY VIEW ---
                    d_col1, d_col2, d_col3 = st.columns(3)
                    with d_col1:
                        st.markdown(
                            f"**Contact:** {engagement.get('client_contact', '')} ({engagement.get('client_contact_title', '')})")
                        st.markdown(f"**Area:** {engagement.get('client_area', '')}")
                    with d_col2:
                        st.markdown(f"**Status:** {engagement.get('status', '')}")
                        st.markdown(f"**Consult Type:** {engagement.get('consult_type', '')}")
                    with d_col3:
                        st.markdown(f"**HRO:** {engagement.get('hro', '')}")
                        st.markdown(f"**Request Type:** {engagement.get('request_type', '')}")
                    st.markdown("**Details:**")
                    st.write(engagement.get('details', ''))

                    st.divider()

                    btn_col1, btn_col2, _ = st.columns([1, 1, 4])
                    with btn_col1:
                        if st.button("📝 Edit", key=f"edit_btn_{engagement['id']}"):
                            st.session_state[edit_key] = True
                            st.rerun()
                    with btn_col2:
                        if st.button("🗑️ Delete", key=f"del_{engagement['id']}"):
                            user_data = [e for e in user_data if e['id'] != engagement['id']]
                            save_engagements(selected_user, user_data, dbx)
                            st.rerun()

# =====================================================================
# PAGE 2: TEAM DASHBOARD (METRICS & CHARTS)
# =====================================================================
elif page == "📈 Team Dashboard":
    st.title("📈 Team Dashboard")
    st.markdown("Consolidated view of all OD engagements across the team.")

    # Load all data into a pandas dataframe
    df = load_all_team_data(dbx)

    if df.empty:
        st.warning("No engagement data found across the team yet.")
    else:
        # 1. Clean and convert the dates for filtering
        df['update_date'] = pd.to_datetime(df['update_date'], errors='coerce')

        # 2. Setup the Filters in the Sidebar
        st.sidebar.subheader("Dashboard Filters")

        # Status Filter
        selected_statuses = st.sidebar.multiselect(
            "Filter by Status:",
            options=STATUS_OPTIONS,
            default=STATUS_OPTIONS  # Default selects all
        )

        # Date Filter
        min_date = df['update_date'].min().date()
        max_date = df['update_date'].max().date()

        date_range = st.sidebar.date_input(
            "Date Range:",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )

        # 3. Apply the Filters to the Data
        if len(date_range) == 2:
            start_date, end_date = date_range
            mask = (
                    (df['update_date'].dt.date >= start_date) &
                    (df['update_date'].dt.date <= end_date) &
                    (df['status'].isin(selected_statuses))
            )
            filtered_df = df[mask]
        else:
            filtered_df = df[df['status'].isin(selected_statuses)]

        # 4. Display Key Metric Numbers
        st.subheader("Overview")
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Engagements", len(filtered_df))
        m2.metric("In Process", len(filtered_df[filtered_df['status'] == 'In Process']))
        m3.metric("Completed", len(filtered_df[filtered_df['status'] == 'Completed']))

        st.divider()

        if filtered_df.empty:
            st.info("No data matches your current filters.")
        else:
            # 5. CHARTS (Using Plotly)
            colA, colB = st.columns(2)

            with colA:
                st.markdown("**Engagements by Consultant**")
                consultant_counts = filtered_df['Consultant'].value_counts().reset_index()
                consultant_counts.columns = ['Consultant', 'Count']
                fig1 = px.bar(consultant_counts, x='Consultant', y='Count', color='Consultant')
                st.plotly_chart(fig1, use_container_width=True)

            with colB:
                st.markdown("**Engagements by OD Service Category**")
                category_counts = filtered_df['service_category'].value_counts().reset_index()
                category_counts.columns = ['Category', 'Count']
                fig2 = px.bar(category_counts, y='Category', x='Count', orientation='h', color='Category')
                fig2.update_layout(showlegend=False, yaxis={'categoryorder': 'total ascending'})
                st.plotly_chart(fig2, use_container_width=True)

            st.divider()

            st.markdown("**Engagements by Client Area**")
            client_area_df = filtered_df[filtered_df['client_area'] != ""]
            if not client_area_df.empty:
                area_counts = client_area_df['client_area'].value_counts().reset_index()
                area_counts.columns = ['Client Area', 'Count']
                fig3 = px.pie(area_counts, names='Client Area', values='Count', hole=0.3)
                st.plotly_chart(fig3, use_container_width=True)
            else:
                st.info("No client areas specified in the filtered data.")

            with st.expander("🔍 View Filtered Raw Data"):
                st.dataframe(filtered_df.drop(columns=['id', 'details'], errors='ignore'), use_container_width=True)
