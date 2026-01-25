import requests

def run_agent(user_id: int, message: str):
    # This function triggers the agent endpoint as if the user sent a message
    MCP_URL = "http://localhost:8000/agent/message"
    resp = requests.post(
        MCP_URL,
        json={"user_id": user_id, "message": message}
    )
    # Optionally handle response or errors here
    return resp.json()
