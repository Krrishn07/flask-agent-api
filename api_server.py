import os
from flask import Flask, request, jsonify
from dotenv import load_dotenv

# --- NEW: Import agent loading functions ---
# Make sure support_agent.py is in the same folder
from support_agent import (
    load_rag_tool,
    load_data_tools, # Updated function name
    load_date_tool,
    load_master_agent
)

# --- Load environment variables early ---
load_dotenv()

# --- Pre-load the agent components (Do this ONCE when the server starts) ---
# This simulates loading models into memory. In production, you'd use a more robust
# setup (like loading within Flask's application context or using a dedicated service).
print("--- Loading AI Agent Tools (This happens once on server start) ---")
rag_tool = load_rag_tool()
product_checker_tool, product_summarizer_tool, data_calculator_tool = load_data_tools()
date_tool = load_date_tool()
master_tools = [rag_tool, product_checker_tool, product_summarizer_tool, data_calculator_tool, date_tool]
master_agent = load_master_agent(master_tools)
print("--- AI Agent Ready ---")

# 1. Create an instance of the Flask class
app = Flask(__name__)

# 2. Define the main route (unchanged)
@app.route('/')
def hello_world():
    return 'Hello, World! Your AI Agent API server is running.'

# --- NEW: Define the /chat API Endpoint ---
@app.route('/chat', methods=['POST']) # Allow only POST requests
def chat_with_agent():
    """
    Receives a user message, runs the agent, and returns the response.
    """
    # 1. Get the JSON data sent by the client
    incoming_data = request.get_json()
    
    # 2. Check if data is valid and contains a 'message'
    if not incoming_data or 'message' not in incoming_data:
        # Return an error response
        return jsonify({"error": "Missing 'message' in JSON payload"}), 400 # Bad Request
        
    user_message = incoming_data['message']
    print(f"\n--- Received Message: {user_message} ---")
    
    try:
        # 3. Run the pre-loaded agent with the user's message
        # IMPORTANT: This assumes your agent's .run() method is thread-safe
        # if you have multiple users. For complex agents, this needs care.
        agent_response = master_agent.run(user_message)
        
        print(f"--- Agent Response: {agent_response} ---")
        
        # 4. Return the agent's response as JSON
        return jsonify({"response": agent_response})
        
    except Exception as e:
        print(f"!!! Agent Error: {e} !!!")
        # Return a generic server error
        return jsonify({"error": "An error occurred while processing your request."}), 500 # Internal Server Error

# 4. Run the Flask development server (unchanged)
if __name__ == '__main__':
    # Setting host='0.0.0.0' makes it accessible on your network (optional)
    app.run(debug=True, port=5000, host='0.0.0.0')
# ```

# ### **Step 3: Understanding the Changes**

# * **Imports:** We added imports for our agent loading functions.
# * **Agent Pre-Loading:** I added code to load all the agent tools and the master agent *once* when the server starts. This is crucial for performance.
# * **`/chat` Route:**
#     * Defined with `@app.route('/chat', methods=['POST'])`.
#     * `request.get_json()`: Reads the JSON data sent in the body of the POST request.
#     * Error Handling: Checks if the data is valid and has a `message`.
#     * `master_agent.run(user_message)`: Calls our pre-loaded agent.
#     * `jsonify({"response": agent_response})`: Sends the agent's answer back to the client, neatly packaged in JSON.
# * `app.run(host='0.0.0.0')`: This makes the server accessible not just from your own computer (`localhost`) but potentially from other devices on your local network (useful for testing).

# ### **Step 4: Run the Updated Server**

# 1.  Make sure you have `support_agent.py`, `faq.txt`, `sales_data.csv`, and `.env` in the same folder as `api_server.py`.
# 2.  Stop the previous Flask server if it's still running (Ctrl+C in the terminal).
# 3.  Run the updated script:
#     ```bash
#     python api_server.py
#     ```
#     You should see the "Loading AI Agent Tools..." messages print once as the server starts.

# ### **Step 5: Test the API Endpoint**

# You can't test a `POST` request easily in a web browser. You need a tool that can send specific types of requests. The most common tool for this is `curl` (command-line) or graphical tools like Postman or Insomnia.

# **Using `curl` (from your terminal):**

# Open a *new* terminal window (leave the server running in the first one) and run this command:

# ```bash
# curl -X POST http://127.0.0.1:5000/chat \
#      -H "Content-Type: application/json" \
#      -d '{"message": "What is your return policy?"}'
# ```

# **Explanation of the `curl` command:**
# * `-X POST`: Specifies that this is a POST request.
# * `http://127.0.0.1:5000/chat`: The URL of our API endpoint.
# * `-H "Content-Type: application/json"`: Tells the server we are sending JSON data.
# * `-d '{"message": "What is your return policy?"}'`: The actual JSON data we are sending in the request body.

# **Expected Output (in the `curl` terminal):**
# You should get back a JSON response like this:

# ```json
# {
#   "response": "We offer a 30-day return policy on all our gadgets. To be eligible for a return, your item must be in the same condition that you received it, unused, with tags, and in its original packaging. You’ll also need the receipt or proof of purchase."
# }

