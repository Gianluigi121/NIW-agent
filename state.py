import uuid
import json
from pathlib import Path

def create_state(user_input: str) -> dict: 
    return {
        "agent_id": str(uuid.uuid4()),
        "user_input": user_input,
        "status": "initialized",
        "phase": "call_llm",
        "previous_response_id": None,
        "pending_tool_calls": [],
        "tool_results": [], 
        "iteration": 0,
        "final_output": None
    }
    
def save_state(state: dict):
    pass

def load_state(agent_id: str) -> dict:
    pass