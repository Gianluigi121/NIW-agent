import asyncio
import inspect
from permissions import check_permission

# Hook callback
def log_result(call):
    print("Execute tools")


# Hook Registry
HOOK_REGISTRY = {
    "before_tool": [log_result], 
    "after_tool": [],
    "before_llm": [],
    "end_llm": []
}

def register_hook(event, callback):
    HOOK_REGISTRY[event].append(callback)


async def trigger_hook(event, *args):
    for callback in HOOK_REGISTRY[event]:
        
        result = callback(*args)
        
        if inspect.isawaitable(result):
            await result
            
    


