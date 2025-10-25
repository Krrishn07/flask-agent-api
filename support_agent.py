# import os
# import pandas as pd
# from dotenv import load_dotenv
# import streamlit as st
# import re
# from datetime import date, datetime

# # LangChain imports
# from langchain_community.document_loaders import TextLoader
# from langchain_community.embeddings import HuggingFaceEmbeddings
# from langchain_community.vectorstores import Chroma
# from langchain_text_splitters import RecursiveCharacterTextSplitter
# from langchain.tools import Tool
# from langchain.agents.agent_types import AgentType
# from langchain_experimental.agents.agent_toolkits import create_pandas_dataframe_agent
# from langchain_google_genai import ChatGoogleGenerativeAI
# from langchain.agents import initialize_agent
# from langchain.memory import ConversationBufferMemory

# # --- 1. SETUP: LOAD API KEYS AND INITIALIZE LLM ---
# load_dotenv()
# GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
# os.environ["GOOGLE_API_KEY"] = GEMINI_API_KEY
# llm = ChatGoogleGenerativeAI(model="gemini-2.5-pro")

# # --- 2. CACHED FUNCTIONS TO LOAD TOOLS AND AGENT ---

# @st.cache_resource
# def load_rag_tool():
#     """Loads the RAG tool for document search."""
#     print("--- Running load_rag_tool() ---")
#     loader = TextLoader("./faq.txt")
#     documents = loader.load()
#     text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
#     docs = text_splitter.split_documents(documents)
#     embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
#     db = Chroma.from_documents(docs, embeddings)
#     retriever = db.as_retriever()
#     return Tool(
#         name="FAQ and Policy Document Search",
#         func=retriever.invoke,
#         description="Use this to answer questions about company policies, such as the return policy, shipping information, and product warranty."
#     )

# # --- NEW: A DEDICATED, EFFICIENT PRODUCT CHECKER TOOL ---
# @st.cache_resource
# def load_product_checker_tool():
#     """
#     Loads the hyper-efficient tool for checking product existence.
#     This function also loads the dataframe, which will be reused.
#     """
#     print("--- Running load_product_checker_tool() ---")
#     try:
#         df = pd.read_csv("sales_data.csv")
#         df['Product'] = df['Product'].str.strip()
#     except FileNotFoundError:
#         st.error("Error: sales_data.csv not found.")
#         st.stop()

#     def check_product_exists(product_name: str) -> str:
#         """
#         Checks if a product exists in the DataFrame. Returns a clear yes/no.
#         This function makes ZERO API calls.
#         """
#         print(f"--- Checking for product: {product_name} ---")
#         # Clean the input to match the data format
#         cleaned_product_name = product_name.strip()
#         if cleaned_product_name in df['Product'].unique():
#             return "Yes, this product exists."
#         else:
#             return f"No, the product '{cleaned_product_name}' does not exist in the database."
    
#     # Return both the tool and the dataframe so we don't load it twice
#     return Tool(
#         name="Product Checker",
#         func=check_product_exists,
#         description="Use this tool FIRST to check if a specific product exists in the database before trying to perform any calculations. The input must be a single product name."
#     ), df


# @st.cache_resource
# def load_db_tool(_df):
#     """
#     Loads the DB tool for data analysis. It now receives the pre-loaded dataframe.
#     Its prompt is now much simpler because it's no longer responsible for checking existence.
#     """
#     print("--- Running load_db_tool() ---")
    
#     pandas_prefix = """
#     You are an expert data analyst. You are working with a pandas DataFrame that contains sales data.
#     Your job is to answer the user's question by writing and executing Python pandas code.
#     You should assume the product being asked about already exists in the DataFrame.
#     """
    
#     pandas_agent = create_pandas_dataframe_agent(
#         llm,
#         _df, # Use the dataframe that was passed in
#         agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
#         prefix=pandas_prefix,
#         verbose=True,
#         handle_parsing_errors=True,
#         allow_dangerous_code=True
#     )
#     return Tool(
#         name="Customer Sales Data Calculator",
#         func=pandas_agent.run,
#         description="Use this tool ONLY AFTER you have confirmed a product exists. Use it to perform calculations like finding total revenue, units sold, or average price for a specific product."
#     )

# @st.cache_resource
# def load_date_tool():
#     """Loads the specialized date calculation tool."""
#     print("--- Running load_date_tool() ---")
#     # ... (This function is unchanged) ...
#     def calculate_date_difference(dates: str) -> str:
#         try:
#             date1_str, date2_str = [d.strip() for d in dates.split(',')]
#             date1 = datetime.strptime(date1_str, '%Y-%m-%d')
#             date2 = datetime.strptime(date2_str, '%Y-%m-%d')
#             difference = abs((date2 - date1).days)
#             return f"The difference is {difference} days."
#         except Exception as e:
#             return f"Error: {e}. Input must be two comma-separated dates in YYYY-MM-DD format."
#     return Tool(
#         name="Date Calculator",
#         func=calculate_date_difference,
#         description="Use this ONLY for calculating the number of days between two specific dates. The input must be a comma-separated list of two dates in YYYY-MM-DD format (e.g., 2023-01-01,2023-01-31)."
#     )

# @st.cache_resource
# def load_master_agent(_tools):
#     """
#     Loads the master agent with its new, smarter instructions.
#     """
#     print("--- Running load_master_agent() ---")
    
#     # --- NEW, SMARTER SYSTEM MESSAGE WITH A WORKFLOW ---
#     system_message = """
#     You are a friendly and helpful customer support agent for 'GadgetWorld'.
#     You have access to a team of specialist tools. You must delegate tasks to them correctly.
    
#     **CRITICAL WORKFLOW FOR PRODUCT QUESTIONS:**
#     1. When a user asks a question about a specific product (e.g., 'Laptop', 'Hoverboard'), you MUST use the 'Product Checker' tool FIRST.
#     2. Look at the output of the 'Product Checker'.
#     3. If the output says the product exists, you can THEN use the 'Customer Sales Data Calculator' tool to answer the user's question about revenue, units sold, etc.
#     4. If the output says the product does not exist, you MUST stop. Report this information back to the user. Do not use the calculator tool.

#     **WORKFLOW FOR RETURNS:**
#     For questions about return eligibility, you must first find the purchase date from the database, then use the date calculator with today's date to see if it's within the 30-day policy.
#     Today's date is {today_date}.
    
#     Always be polite and professional.
#     """
    
#     if "memory" not in st.session_state:
#         st.session_state.memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True)
#     today = date.today().strftime('%Y-%m-%d')
#     formatted_system_message = system_message.format(today_date=today)
#     master_agent = initialize_agent(_tools, llm, agent=AgentType.CONVERSATIONAL_REACT_DESCRIPTION, verbose=True, memory=st.session_state.memory, agent_kwargs={"system_message": formatted_system_message}, handle_parsing_errors=True)
#     return master_agent

# # --- 3. BUILD THE STREAMLIT UI ---
# st.title("🤖 GadgetWorld Support Agent (Professional Architecture)")
# st.write("I can answer policy questions, look up orders, and handle date calculations.")

# # Load all the specialist tools using the new architecture
# rag_tool = load_rag_tool()
# product_checker_tool, df = load_product_checker_tool() # Load the new tool AND the dataframe
# db_tool = load_db_tool(df) # Pass the dataframe to the DB tool
# date_tool = load_date_tool()

# # The master agent's toolbox is now more specialized
# master_tools = [rag_tool, product_checker_tool, db_tool, date_tool]
# master_agent = load_master_agent(master_tools)

# prompt = st.text_input("Ask your question here:")

# if prompt:
#     with st.spinner("Agent is delegating tasks..."):
#         response = master_agent.run(prompt)
#         st.write(response)



import os
import pandas as pd
from dotenv import load_dotenv
import streamlit as st
import re
from datetime import date, datetime

# LangChain imports
from langchain_community.document_loaders import TextLoader
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain.tools import Tool
from langchain.agents.agent_types import AgentType
from langchain_experimental.agents.agent_toolkits import create_pandas_dataframe_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import initialize_agent
from langchain.memory import ConversationBufferMemory

# --- 1. SETUP: LOAD API KEYS AND INITIALIZE LLM ---
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
os.environ["GOOGLE_API_KEY"] = GEMINI_API_KEY
llm = ChatGoogleGenerativeAI(model="gemini-2.5-pro")

# --- 2. CACHED FUNCTIONS TO LOAD TOOLS AND AGENT ---

@st.cache_resource
def load_rag_tool():
    """Loads the RAG tool for document search."""
    print("--- Running load_rag_tool() ---")
    loader = TextLoader("./faq.txt")
    # ... (rest of function is unchanged)
    documents = loader.load()
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    docs = text_splitter.split_documents(documents)
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    db = Chroma.from_documents(docs, embeddings)
    retriever = db.as_retriever()
    return Tool(
        name="FAQ and Policy Document Search",
        func=retriever.invoke,
        description="Use this to answer questions about company policies, like returns, shipping, and warranties."
    )

# --- NEW 3-TIER DATA TEAM ---
@st.cache_resource
def load_data_tools():
    """Loads all three specialized data tools."""
    print("--- Running load_data_tools() ---")
    try:
        df = pd.read_csv("sales_data.csv")
        df['Product'] = df['Product'].str.strip()
    except FileNotFoundError:
        st.error("Error: sales_data.csv not found.")
        st.stop()

    # Tool 1: The Receptionist (Fast, cheap, zero API calls)
    def check_product_exists(product_name: str) -> str:
        cleaned_product_name = product_name.strip()
        if cleaned_product_name in df['Product'].unique():
            return "Yes, this product exists."
        else:
            return f"No, the product '{cleaned_product_name}' does not exist."
    
    product_checker_tool = Tool(
        name="Product Checker",
        func=check_product_exists,
        description="Use this FIRST to check if a product exists. Input must be a single product name."
    )

    # Tool 2: The Front Desk Clerk (Simple summary, zero API calls)
    def summarize_product_info(product_name: str) -> str:
        cleaned_product_name = product_name.strip()
        product_data = df[df['Product'] == cleaned_product_name].to_string()
        return f"Here is the available sales data for '{cleaned_product_name}':\n{product_data}"

    product_summarizer_tool = Tool(
        name="Product Summarizer",
        func=summarize_product_info,
        description="Use this for vague questions like 'Tell me about [product name]'. It provides a simple summary of the product's sales data. Use this AFTER you have confirmed the product exists."
    )

    # Tool 3: The Accounting Department (Powerful, 'expensive' agent for calculations)
    pandas_agent = create_pandas_dataframe_agent(
        llm,
        df,
        agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        verbose=True,
        handle_parsing_errors=True,
        allow_dangerous_code=True
    )
    
    data_calculator_tool = Tool(
        name="Sales Data Calculator",
        func=pandas_agent.run,
        description="Use this ONLY for specific questions that require calculations like 'total revenue', 'how many units', 'average price', etc. Use this AFTER you have confirmed the product exists."
    )

    return product_checker_tool, product_summarizer_tool, data_calculator_tool

@st.cache_resource
def load_date_tool():
    """Loads the specialized date calculation tool."""
    print("--- Running load_date_tool() ---")
    # ... (This function is unchanged) ...
    def calculate_date_difference(dates: str) -> str:
        try:
            date1_str, date2_str = [d.strip() for d in dates.split(',')]
            date1 = datetime.strptime(date1_str, '%Y-%m-%d')
            date2 = datetime.strptime(date2_str, '%Y-%m-%d')
            difference = abs((date2 - date1).days)
            return f"The difference is {difference} days."
        except Exception as e:
            return f"Error: {e}. Input must be two comma-separated dates in YYYY-MM-DD format."
    return Tool(
        name="Date Calculator",
        func=calculate_date_difference,
        description="Use this ONLY for calculating days between two dates. Input must be two comma-separated dates in YYYY-MM-DD format."
    )

@st.cache_resource
def load_master_agent(_tools):
    """Loads the master agent with its new, smarter instructions."""
    print("--- Running load_master_agent() ---")
    
    # --- NEW, SOPHISTICATED SYSTEM MESSAGE WITH A WORKFLOW ---
    system_message = """
    You are a friendly and helpful customer support agent for 'GadgetWorld'.
    You have a team of specialist tools and you must delegate tasks to them correctly.

    **CRITICAL WORKFLOW FOR ALL PRODUCT QUESTIONS:**
    1.  First, ALWAYS use the 'Product Checker' tool to see if the product exists.
    2.  If the product exists, look at the user's original question to decide the next step:
        a.  If the question is vague (e.g., 'Tell me about...'), use the 'Product Summarizer' tool.
        b.  If the question asks for a specific calculation (e.g., 'total revenue', 'how many units', 'average price'), use the 'Sales Data Calculator' tool.
    3.  If the product does not exist, you MUST stop. Report this information to the user. Do not use any other tools.
    
    Today's date is {today_date}. Always be polite and professional.
    """
    
    if "memory" not in st.session_state:
        st.session_state.memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True)
    today = date.today().strftime('%Y-%m-%d')
    formatted_system_message = system_message.format(today_date=today)
    master_agent = initialize_agent(_tools, llm, agent=AgentType.CONVERSATIONAL_REACT_DESCRIPTION, verbose=True, memory=st.session_state.memory, agent_kwargs={"system_message": formatted_system_message}, handle_parsing_errors=True)
    return master_agent

# --- 3. BUILD THE STREAMLIT UI ---
st.title("🤖 GadgetWorld Support Agent (Professional Architecture)")
st.write("I can answer policy questions, look up orders, and handle date calculations.")

# Load all the specialist tools using the new architecture
rag_tool = load_rag_tool()
product_checker_tool, product_summarizer_tool, data_calculator_tool = load_data_tools()
date_tool = load_date_tool()

# The master agent's toolbox is now highly specialized
master_tools = [rag_tool, product_checker_tool, product_summarizer_tool, data_calculator_tool, date_tool]
master_agent = load_master_agent(master_tools)

prompt = st.text_input("Ask your question here:")

if prompt:
    with st.spinner("Agent is delegating tasks..."):
        response = master_agent.run(prompt)
        st.write(response)

