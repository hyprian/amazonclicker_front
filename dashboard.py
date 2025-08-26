# dashboard.py

import streamlit as st
import requests
import time
import pandas as pd

# --- Page Configuration ---
st.set_page_config(page_title="Clicker Bot Dashboard", layout="wide")

# --- API Communication ---
st.sidebar.title("🔗 API Configuration")
# Use session_state to persist the URL across reruns
if 'api_base_url' not in st.session_state:
    st.session_state.api_base_url = ""

api_url_input = st.sidebar.text_input(
    "Enter your Tunnel URL", 
    value=st.session_state.api_base_url,
    placeholder="e.g., https://your-tunnel.ngrok.io"
)
st.session_state.api_base_url = api_url_input.strip()


def api_request(method, endpoint, **kwargs):
    """Helper function to make API requests and handle errors."""
    if not st.session_state.api_base_url:
        st.error("API Tunnel URL is not set. Please configure it in the sidebar.")
        return None
    
    url = f"{st.session_state.api_base_url}/{endpoint}"
    try:
        response = requests.request(method, url, timeout=10, **kwargs)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"API request failed: {e}")
        return None

# --- UI Layout ---
st.sidebar.title("🤖 Clicker Bot")
page = st.sidebar.radio("Navigation", ["Run Bot", "Settings"])

# Initialize session state for bot status
if 'bot_is_running' not in st.session_state:
    st.session_state.bot_is_running = False

# -------------------------------
# Run Bot Page
# -------------------------------
if page == "Run Bot":
    st.title("▶ Clicker Bot Control")
    st.write("Start or stop the bot process on your local machine and view its live output.")

    if not st.session_state.api_base_url:
        st.warning("Please enter your API Tunnel URL in the sidebar to connect to the bot.")
    else:
        # Fetch current status
        status_data = api_request('GET', 'status')
        if status_data:
            st.session_state.bot_is_running = status_data.get('running', False)

        col1, col2 = st.columns(2)
        with col1:
            if st.button("🚀 Start Bot", disabled=st.session_state.bot_is_running, use_container_width=True):
                response = api_request('POST', 'start')
                if response and response.get('status') == 'success':
                    st.success("Bot start command sent successfully!")
                    st.session_state.bot_is_running = True
                    time.sleep(1) # Give a moment for the status to update
                    st.experimental_rerun()
        with col2:
            if st.button("🛑 Stop Bot", disabled=not st.session_state.bot_is_running, use_container_width=True):
                response = api_request('POST', 'stop')
                if response and response.get('status') == 'success':
                    st.info("Bot stop command sent.")
                    st.session_state.bot_is_running = False
                    time.sleep(1)
                    st.experimental_rerun()

        st.markdown(f"**Bot Status:** {'🟢 Running' if st.session_state.bot_is_running else '🔴 Stopped'}")

        # Live Output
        st.subheader("Live Terminal Output")
        log_box = st.empty()
        
        if st.session_state.bot_is_running:
            while True:
                log_data = api_request('GET', 'logs')
                if log_data:
                    log_box.code(log_data.get('logs', 'Fetching logs...'), language="bash")
                
                # Check status again to break the loop if stopped from another session
                status_data = api_request('GET', 'status')
                if not (status_data and status_data.get('running')):
                    st.session_state.bot_is_running = False
                    st.info("Bot has stopped. Log streaming finished.")
                    break
                
                time.sleep(2) # Poll for logs every 2 seconds
        else:
            log_box.code("Bot is not running. Start the bot to see live logs.", language="bash")


# -------------------------------
# Settings Page
# -------------------------------
elif page == "Settings":
    st.title("⚙ Settings Configuration")
    st.write("Configure the bot's behavior on your local machine.")

    if not st.session_state.api_base_url:
        st.warning("Please enter your API Tunnel URL in the sidebar to load and save settings.")
    else:
        # Load settings from the API
        settings_data = api_request('GET', 'settings')

        if settings_data:
            yaml_config = settings_data.get("yaml_config", {})
            csv_config = settings_data.get("csv_config", {})

            # --- Global YAML Settings ---
            st.subheader("🌍 Global Bot Settings (config.yaml)")
            
            yaml_config["debug_mode"] = st.checkbox("Debug Mode", value=yaml_config.get("debug_mode", False))
            yaml_config["Clicks_per_Day"] = st.number_input("Clicks per Day", min_value=1, max_value=500, value=yaml_config.get("Clicks_per_Day", 10))
            yaml_config["default_threads"] = st.number_input("Default Threads", min_value=1, value=yaml_config.get("default_threads", 8))
            yaml_config["headless_mode"] = st.checkbox("Headless Mode", value=yaml_config.get("headless_mode", True))
            yaml_config["playwright_timeout"] = st.number_input("Playwright Timeout (ms)", min_value=1000, step=1000, value=yaml_config.get("playwright_timeout", 60000))
            yaml_config["output_directory"] = st.text_input("Output Directory", value=yaml_config.get("output_directory", "output"))

            # --- Product CSV Settings ---
            st.subheader("📊 Product Config (clicker_config.csv - Applied to all rows)")

            csv_config["timeframe"] = st.number_input("Timeframe (Hours)", min_value=1, max_value=24, value=csv_config.get("timeframe", 24))
            csv_config["min_page_time"] = st.number_input("Min Page Time (Seconds)", min_value=1, value=csv_config.get("min_page_time", 20))
            csv_config["max_page_time"] = st.number_input("Max Page Time (Seconds)", min_value=1, value=csv_config.get("max_page_time", 180))
            csv_config["min_scroll"] = st.number_input("Min Scroll Time (Seconds)", min_value=1, value=csv_config.get("min_scroll", 5))
            csv_config["max_scroll"] = st.number_input("Max Scroll Time (Seconds)", min_value=1, value=csv_config.get("max_scroll", 180))

            # --- Save Both Configs ---
            if st.button("💾 Save All Settings to Local Machine"):
                payload = {
                    "yaml_config": yaml_config,
                    "csv_config": csv_config
                }
                response = api_request('POST', 'settings', json=payload)
                if response and response.get('status') == 'success':
                    st.success("✅ Settings saved successfully on your local machine!")
                else:
                    st.error("⚠️ Failed to save settings.")
        else:
            st.error("Could not load settings from the API. Check the connection.")