import json
from pathlib import Path
import asyncio

PERMISSIONS = {
    "web_search": "allow", 
    "read_file": "allow", 
    "write_file": "ask", 
    "delete_file": "deny"
}

async def request_approval(call):
    print(f"Tool: {call.name}")
    print(f"Arguments: {call.arguments}")
    
    answer = await asyncio.to_thread(
        input,
        "Do you approve? (y/n)"
    )
    return answer.strip().lower == "y"


async def check_permission(call):
    permission = PERMISSIONS.get(call.name, "deny")
    
    if permission == "deny":
        raise PermissionError(
            f"Tool {call.name} is not permitted"
        )
        
    elif permission == "ask":
        approved = await request_approval(call)
        
        if approved:
            return
        else:
            raise PermissionError(f"User denied the request")
        
    elif permission == "allow":
        return

