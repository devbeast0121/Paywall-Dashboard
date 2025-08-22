import streamlit as st
import streamlit_authenticator as stauth
import yaml
from yaml.loader import SafeLoader
import re
from sqlalchemy import create_engine
from sqlalchemy.sql import text
import pyperclip
import os
from dotenv import load_dotenv
import json

# Load environment variables
load_dotenv()

def get_database_url():
    return f"mysql+pymysql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"

def generate_sql_queries(app_version, paywall_ids, elusive_config_id=329):
    clean_paywall_ids = ','.join(str(id).strip() for id in paywall_ids)
    
    queries = [
        f"UPDATE `paywalldev`.`paywalls` SET `enabled` = 1, `appleVersion` = '{app_version}' WHERE `id` IN ({clean_paywall_ids});",
        "",
        "UPDATE `paywalldev`.`server_settings` SET `value` = `value`+1 where `id` = 1;",
        "",
        f"UPDATE `paywalldev`.`elusiveConfig` SET `enabled`=1, `meta` = JSON_SET(`meta`, '$.required[0].version', '{app_version}') WHERE `id` = {elusive_config_id};",
        "",
        "UPDATE `paywalldev`.`server_settings` SET `value` = `value`+1 where id in(1,17);"
    ]
    
    return '\n'.join(queries)

def execute_queries(queries):
    try:
        engine = create_engine(get_database_url())
        with engine.begin() as conn:
            # Split queries and filter out comments and empty lines
            queries_list = [q.strip() for q in queries.split(';') 
                          if q.strip() and not q.strip().startswith('--')]
            
            # Execute each valid query
            for query in queries_list:
                if query:  # Extra check to ensure query is not empty
                    st.info(f"Executing query:\n{query}")
                    conn.execute(text(query))
                    st.success(f"✅ Query executed successfully!")
        
        st.success("✅ All queries completed!")
        st.balloons()
        return True
    except Exception as e:
        st.error(f"Database error: {str(e)}")
        return False

def test_connection():
    try:
        engine = create_engine(get_database_url())
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            st.success("✅ Successfully connected to MySQL database!")
            
    except Exception as e:
        st.error(f"❌ Database connection failed: {str(e)}")
        print(f"Error: {str(e)}")

def settings_input():
    st.header("Configuration Settings")
    
    # Add test connection button
    if st.button("Test Database Connection"):
        test_connection()
    
    col1, col2 = st.columns(2)
    
    with col1:
        config_app_version = st.text_input(
            "Configuration App Version",
            placeholder="e.g., 1.0.1",
            help="Enter the app version for configuration"
        )
    
    with col2:
        config_paywall_ids = st.text_input(
            "Configuration Paywall IDs",
            placeholder="e.g., 1663, 1664",
            help="Enter comma-separated paywall IDs"
        )
    
    elusive_config_id = st.text_input(
        "Elusive Config ID",
        value="329",
        help="Enter the elusive configuration ID"
    )
    
    # Store input values in session state
    if 'current_queries' not in st.session_state:
        st.session_state.current_queries = None
    
    generate_button = st.button("Generate SQL Queries")
    
    if generate_button:
        if not re.match(r'^\d+\.\d+\.\d+$', config_app_version):
            st.error("Please enter a valid app version")
        elif not config_paywall_ids:
            st.error("Please enter paywall IDs")
        elif not all(id.strip().isdigit() for id in config_paywall_ids.split(',')):
            st.error("Please enter valid paywall IDs (numbers only)")
        elif not elusive_config_id.isdigit():
            st.error("Please enter a valid elusive config ID")
        else:
            try:
                paywall_id_list = [int(id.strip()) for id in config_paywall_ids.split(',')]
                queries = generate_sql_queries(config_app_version, paywall_id_list, int(elusive_config_id))
                st.session_state.current_queries = queries
                st.code(queries, language='sql')
            except Exception as e:
                st.error(f"Error generating queries: {str(e)}")

    # Only show action buttons if we have queries
    if st.session_state.current_queries:
        col1, col2 = st.columns(2)
        with col1:
            execute_button = st.button("Execute Queries", key="execute_button")
            if execute_button:
                execute_queries(st.session_state.current_queries)
        
        with col2:
            copy_button = st.button("Copy to Clipboard", key="copy_button")
            if copy_button:
                try:
                    pyperclip.copy(st.session_state.current_queries)
                    st.success("✅ Queries copied to clipboard!")
                except Exception as e:
                    st.error(f"Could not copy to clipboard: {str(e)}")
                    st.info("As a workaround, you can manually select and copy the queries above.")

def show_preview(html_content):
    """Helper function to show HTML preview"""
    styled_html = f"""
        <!DOCTYPE html>
        <html style="height: 100%;">
        <head>
            <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
            <style>
                html, body {{
                    height: 100%;
                    margin: 0;
                    padding: 0;
                }}
                .content-wrapper {{
                    width: 100%;
                    height: 100%;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                }}
                iframe {{
                    display: flex;
                    margin: 0 auto;
                }}
            </style>
        </head>
        <body>
            <div class="content-wrapper">
                {html_content}
            </div>
        </body>
        </html>
    """
    st.components.v1.html(styled_html, width=390, height=800)

def update_paywall(paywall_id, html_content):
    """
    Update paywall with new HTML content
    """
    try:
        engine = create_engine(get_database_url())
        with engine.begin() as conn:  # Using begin() for transaction management
            # First fetch existing paywall
            select_query = text("SELECT applePayload FROM paywalls WHERE id = :id")
            result = conn.execute(select_query, {"id": paywall_id}).fetchone()
            
            if not result or not result[0]:
                st.error("Paywall not found")
                return False
                
            try:
                # Parse existing payload
                existing_payload = json.loads(result[0])
                
                # Create new payload with existing hids
                new_payload = {
                    "hids": existing_payload.get("hids", ["InkHunter.inkHunter.premium_week.premium_week"]),
                    "html": html_content
                }
                
                # Convert to JSON string with proper escaping
                json_payload = json.dumps(new_payload, ensure_ascii=False)
                
                # Update paywall
                update_query = text("""
                    UPDATE paywalldev.paywalls 
                    SET enabled = 1,
                        applePayload = :payload,
                        package = 'InkHunter.inkHunter',
                        appleVersion = '0.0.0',
                        minOsVersion = '0.0.0',
                        client = 1
                    WHERE id = :id
                """)
                
                # Execute update within transaction
                conn.execute(update_query, {
                    "payload": json_payload,
                    "id": paywall_id
                })
                
                # Update cache settings
                conn.execute(text("UPDATE paywalldev.server_settings SET value = value + 1 WHERE id = 1"))
                conn.execute(text("UPDATE paywalldev.server_settings SET value = value + 1 WHERE id in (1, 17)"))
                
                return True
                
            except json.JSONDecodeError as je:
                st.error(f"Error parsing JSON: {str(je)}")
                return False
                
    except Exception as e:
        st.error(f"Database error: {str(e)}")
        return False

def paywall_preview():
    st.header("Paywall Preview")
    
    # Initialize session states
    if 'html_content' not in st.session_state:
        st.session_state.html_content = ''
    if 'payload' not in st.session_state:
        st.session_state.payload = None
        
    # Create tabs
    fetch_tab, update_tab = st.tabs(["Fetch Paywall", "Update Paywall"])
    
    with fetch_tab:
        st.subheader("Fetch Paywall HTML")
        paywall_id = st.text_input("Enter Paywall ID", key="fetch_paywall_id")
        
        if st.button("Fetch Paywall"):
            if paywall_id and paywall_id.isdigit():
                try:
                    engine = create_engine(get_database_url())
                    with engine.connect() as conn:
                        query = text("SELECT applePayload FROM paywalls WHERE id = :id")
                        result = conn.execute(query, {"id": paywall_id}).fetchone()
                        
                        if result and result[0]:
                            payload = json.loads(result[0])
                            if "html" in payload:
                                st.session_state.html_content = payload["html"]
                                st.session_state.payload = payload
                                st.success("✅ Paywall fetched successfully!")
                            else:
                                st.error("No HTML content found in paywall")
                        else:
                            st.error("Paywall not found")
                except Exception as e:
                    st.error(f"Error fetching paywall: {str(e)}")
            else:
                st.error("Please enter a valid paywall ID")
                
        col1, col2 = st.columns(2)
        
        with col1:
            content_area = st.text_area(
                "HTML Content",
                value=st.session_state.html_content,
                height=800,
                key='fetch_html_area'
            )
            st.session_state.html_content = content_area
            
            if st.button("Copy HTML", key='fetch_copy'):
                pyperclip.copy(st.session_state.html_content)
                st.success("✅ HTML copied to clipboard!")
        
        with col2:
            st.subheader("Preview")
            if st.session_state.html_content:
                show_preview(st.session_state.html_content)
    
    with update_tab:
        st.subheader("Update Paywall HTML")
        update_paywall_id = st.text_input("Enter Paywall ID", key="update_paywall_id")
        
        col1, col2 = st.columns(2)
        
        with col1:
            update_content = st.text_area(
                "HTML Content",
                value=st.session_state.html_content,
                height=800,
                key='update_html_area'
            )
            st.session_state.html_content = update_content
            
            button_col1, button_col2 = st.columns(2)

            with button_col1:
                if st.button("Preview & Copy HTML", key='copy_button'):
                    pyperclip.copy(st.session_state.html_content)
                    st.success("✅ HTML preview & copied to clipboard!")

            with button_col2:
                if st.button("Update Paywall", key='update_button'):
                    if update_paywall_id and update_paywall_id.isdigit() and st.session_state.html_content:
                        if update_paywall(update_paywall_id, st.session_state.html_content):
                            st.success("✅ Paywall updated successfully!")
                            st.balloons()
                    else:
                        st.error("Please enter both a valid paywall ID and HTML content")
        
        with col2:
            st.subheader("Preview")
            if st.session_state.html_content:
                show_preview(st.session_state.html_content)
                
def sidebar():
    with st.sidebar:
        st.title("Navigation")
        
        if 'current_page' not in st.session_state:
            st.session_state.current_page = "Query Generator"
        
        if st.button("Query Generator"):
            st.session_state.current_page = "Query Generator"
        
        if st.button("Paywall Preview"):
            st.session_state.current_page = "Paywall Preview"
        
        return st.session_state.current_page

def main():
    if 'sql_queries' not in st.session_state:
        st.session_state['sql_queries'] = ''

    with open('./config.yaml') as file:
        config = yaml.load(file, Loader=SafeLoader)
    
    authenticator = stauth.Authenticate(
        config['credentials'],
        config['cookie']['name'],
        config['cookie']['key'],
        config['cookie']['expiry_days']
    )
    
    authenticator.login('main')
    
    if st.session_state["authentication_status"]:
        page = sidebar()
        authenticator.logout('Log out')
        
        name = st.session_state["name"]
        st.write(f'Welcome *{name}*')
        
        if page == "Query Generator":
            settings_input()
        else:
            paywall_preview()
            
    elif st.session_state["authentication_status"] is False:
        st.error('Username/password is incorrect')
    elif st.session_state["authentication_status"] is None:
        st.warning('Please enter your username and password')

if __name__ == '__main__':
    st.set_page_config(layout="wide", page_title="Dashboard")
    main()