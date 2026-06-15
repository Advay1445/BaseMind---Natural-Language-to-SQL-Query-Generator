import streamlit as st
st.set_page_config(page_title="BaseMind", page_icon="🚀")

from pathlib import Path
from langchain_community.agent_toolkits import create_sql_agent
from langchain_community.utilities import SQLDatabase
from langchain_classic.agents import AgentType
from langchain_community.callbacks import StreamlitCallbackHandler
from langchain_community.agent_toolkits import SQLDatabaseToolkit
from sqlalchemy import create_engine
import sqlite3
from langchain_groq import ChatGroq
from urllib.parse import quote_plus
import streamlit_authenticator as stauth
import yaml
from yaml.loader import SafeLoader

st.markdown("""
    <style>
    .main {
        background-color: #10B981;
    }
    .stButton>button {
        border-radius: 10px;
        border: 5px solid #10B981;
        background-color: #E6DFDA;
        color: #0A0C10;
    }
    [data-testid="stSidebar"] {
        background-image: linear-gradient(#00022B, #000000);
        color: #E6EDF3;
    }
    @keyframes fadeInUp {
        from {
            opacity: 0;
            transform: translateY(30px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }

    .main-title {
        text-align: center;
        font-family: 'Inter', sans-serif;
        font-weight: 800;
        font-size: 3.5rem;
        color: #E6EDF3;
        animation: fadeInUp 1.2s ease-out;
        margin-top: 20px;
    }
    
    .subtitle {
        text-align: center;
        font-size: 1.2rem;
        animation: fadeInUp 1.8s ease-out;
        margin-bottom: 20px;
    }
    </style>
    """, unsafe_allow_html=True)

# --- 1. AUTHENTICATION SETUP ---
config_path = Path(__file__).parent / 'config.yaml'

if not config_path.exists():
    default_config = {
        'credentials': {
            'usernames': {
                'admin': {
                    'name': 'Admin',
                    'password': 'admin'
                }
            }
        },
        'cookie': {
            'name': 'basemind_login',
            'key': 'random_secret_key_please_change',
            'expiry_days': 30
        }
    }
    with open(config_path, 'w') as file:
        yaml.dump(default_config, file, default_flow_style=False)
    st.warning('config.yaml not found. Created default config.yaml in app directory. Please update credentials.')

with open(config_path) as file:
    config = yaml.load(file, Loader=SafeLoader)

# compatibility: old key "users" -> new key "usernames"
if 'credentials' in config and 'users' in config['credentials']:
    config['credentials']['usernames'] = config['credentials'].pop('users')

authenticator = stauth.Authenticate(
    config['credentials'],
    config['cookie']['name'],
    config['cookie']['key'],
    config['cookie']['expiry_days']
)

# --- 2. LOGIN / SIGNUP UI ---
if not st.session_state.get("authentication_status"):
    # Create a toggle for Login vs Sign Up
    auth_mode = st.radio("Select Action", ["Login", "Sign Up"], horizontal=True)

    if auth_mode == "Sign Up":
        try:
            # This allows a new user to create an account. pre_authorized=None allows anyone to register.
            register_info = authenticator.register_user('main', pre_authorized=None)
            if register_info and all(register_info):
                st.success('User registered successfully! Please switch to Login.')
                # Save the new user data back to the YAML file
                with open('config.yaml', 'w') as file:
                    yaml.dump(config, file, default_flow_style=False)
        except Exception as e:
            st.error(f"Registration Error: {e}")

    else:
        # Standard Login Form
        authenticator.login('main')

        authentication_status = st.session_state.get('authentication_status')
        if authentication_status is False:
            st.error('Username/password is incorrect')
        elif authentication_status is None:
            st.warning('Please enter your username and password')


if st.session_state.get("authentication_status"):
    
    # logout button in sidebar
    with st.sidebar:
        authenticator.logout('⏻', location='sidebar')
    st.markdown(f'''
            <div style="background-image: linear-gradient(#00022B, #000000); border: 1px solid #FFFFFF; border-radius: 1rem; padding: 45px;text-align: center; margin-bottom: 25px;">
                <h4 class="main-title" style="color:whitesmoke; margin: 0; font-weight: 600;font-size:36px;font-family:Verdana">BaseMind: Talk to your data.</h4>
                <p class="subtitle" style="color: gray; margin-top: 8px;font-size:30px;font-weight:600;font-family:Verdana">Welcome {st.session_state['username']}</p>
            </div>
        ''', unsafe_allow_html=True)


    # INJECTION_WARNING = """
    # SQL agent can be vulnerable to prompt injection. Use a db role with limit permissions.
    # """

    LOCALDB = "USE_LOCALDB"
    MYSQL = "USE_MYSQL"

    radio_opt = ['Use SQLite3 Database - Student.db','Connect to your database'] #options for radio button
    selected_opt = st.sidebar.radio(label='Choose the db which you want to chat',options=radio_opt) #this is a select button where the user can either select the already created database or its own database

    if radio_opt.index(selected_opt)==1: #if user selects its own database, it has to enter the credentials of its database
        db_uri=MYSQL
        mysql_host = st.sidebar.text_input("MYSQL Host Name")
        mysql_user = st.sidebar.text_input("MYSQL Username")
        mysql_password = st.sidebar.text_input("MYSQL Password",type="password")
        mysql_db = st.sidebar.text_input("MYSQL Database")
    else:
        db_uri = LOCALDB

    api_key = st.sidebar.text_input(label="GROQ API KEY",type='password')

    if not db_uri:
        st.info("Please enter the database information and URI!")

    if not api_key:
        st.info("Please add the GROQ API KEY!")
        st.stop()


    #LLM MODEL:
    llm=ChatGroq(groq_api_key=api_key,model_name="llama-3.3-70b-versatile",streaming=True)

    #cache storage
    @st.cache_resource(ttl="2h") #ttl is the time limit for which the data will be stored in the cache. Here we have set this to 2 hours
    def configure_db(db_uri,mysql_host=None,mysql_user=None,mysql_password=None,mysql_db=None):
        if db_uri==LOCALDB:
            dbfilepath = (Path(__file__).parent/"student_data").absolute()
            print(dbfilepath)
            creator = lambda:sqlite3.connect(f"file:{dbfilepath}?mode=ro",uri=True)
            return SQLDatabase(create_engine("sqlite:///",creator=creator))
        elif db_uri==MYSQL:
            if not (mysql_host and mysql_user and mysql_password and mysql_db):
                st.error("Please provide all MYSQL connection details.")
                st.stop()
            encoded_password = quote_plus(mysql_password)
            return SQLDatabase(create_engine(f"mysql+mysqlconnector://{mysql_user}:{encoded_password}@{mysql_host}/{mysql_db}"))

    if db_uri==MYSQL:
        db=configure_db(db_uri,mysql_host,mysql_user,mysql_password,mysql_db)
    else:
        db=configure_db(db_uri)
    ##***********************************TOOLKIT******************************************
    toolkit = SQLDatabaseToolkit(db=db,llm=llm)
    agent = create_sql_agent(
        llm=llm,
        toolkit=toolkit,
        verbose=True,
        agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        max_iterations=20,
        top_k=100,
        handle_parsing_errors=True,
    )

    if "messages" not in st.session_state or st.sidebar.button("Clear message history"):
        st.session_state["messages"]=[{"role":"assistant","content":"How can I help you?"}]

    for msg in st.session_state.messages:
        st.chat_message(msg["role"]).write(msg["content"])
    user_query = st.chat_input(placeholder="Ask anything from the database")

    if user_query:
        st.session_state.messages.append({"role":"user","content":user_query})
        st.chat_message("user").write(user_query)

        with st.chat_message("assistant"):
            streamlit_callback = StreamlitCallbackHandler(st.container())
            response = agent.run(user_query,callbacks=[streamlit_callback])
            st.session_state.messages.append({"role":"assistant","content":response})
            st.write(response)
