import asyncio
import json

from dotenv import load_dotenv
from openai import AsyncOpenAI
from openai.types.responses import ResponseFunctionToolCall

from hooks import trigger_hook
from tools import TOOLS, tool_registry
from state import *
from venue_agent import INSTRUCTIONS

load_dotenv()  # read OPENAI_API_KEY from the .env file
client = AsyncOpenAI()

MODEL = "gpt-6-luna"  # low-cost model, good for development


async def execute_tool(call: ResponseFunctionToolCall) -> dict:
    try:
        name = call.name
        arguments = json.loads(call.arguments)  # convert json string to a dict

        await trigger_hook("before_tool", call)

        function = tool_registry[name]
        result = await function(**arguments)
        
        await trigger_hook("after_tool", call)
    except Exception as e:
        result = f"Tool error: {type(e).__name__}: {e}"
        print(result)

    return {
        "type": "function_call_output",
        "output": result,
        "call_id": call.call_id
    }


async def call_llm(state: dict, INSTRUCTIONS: str):
    if state["previous_response_id"] is None:
        response = await client.responses.create(
            model=MODEL,
            instructions=INSTRUCTIONS,
            input=state['user_input'],
            tools=TOOLS,
            store=True
        )
    
    else: 
        response = await client.response.create(
            model=MODEL,
            instructions=INSTRUCTIONS,
            previous_response_id=state["previous_response_id"],
            input=state['tool_results'],
            tools=TOOLS,
            store=True
        )
    return response


'''
1. Call LLM: get final_output / tool_calls
2. Save state
'''
async def handle_llm_phase(state: dict, INSTRUCTIONS: str):
    response = await call_llm(state, INSTRUCTIONS)
    
    state["previous_response_id"] = response.id
    state["iteration"] += 1
    
    tool_calls = [
        item for item in response.output
        if item.type == "function_call"
    ]
    
    state["tool_results"] = []
    
    if tool_calls:
        state["pending_tool_calls"] = [
            call.model_dump(mode="json")
            for call in tool_calls
        ]
        state["phase"] = "execute_tools"
    else:
        state["final_output"] = response.output_text
        state["status"] = "completed"
        state["phase"] = "done"
        
    save_state(state)
    
    

'''
1. Get the tool calls from State
2. Run the function and save the results to the State
'''
async def handle_tool_phase(state: dict):
    calls = [
        ResponseFunctionToolCall.model_validate(call)
        for call in state["pending_tool_calls"]
    ]
    
    tool_results = asyncio.gather(
        *(execute_tool(call) for call in calls)
    )
    
    state["pending_tool_calls"] = []
    state["tool_results"] = tool_results
    state["phase"] = "call_llm"
    
    save_state(state)





# async def run_agent(instructions: str, user_input: str, max_steps: int = 10):
#     history = [
#         {
#             "role": "user",
#             "content": user_input
#         }
#     ]

#     for step in range(max_steps):
#         response = await client.responses.create(
#             model=MODEL,
#             instructions=instructions,
#             input=history,
#             tools=TOOLS,
#             store=False,
#             # needed to pass reasoning back to the model when store=False
#             include=["reasoning.encrypted_content"]
#         )

#         # Append LLM response for tool use
#         history.extend(response.output)

#         tool_calls = [
#             item for item in response.output if item.type == "function_call"
#         ]

#         if not tool_calls:
#             return response.output_text

#         tool_outputs = await asyncio.gather(
#             *(execute_tool(call) for call in tool_calls)
#         )

#         # Append tool output
#         history.extend(tool_outputs)

#     raise RuntimeError(f"No final answer after {max_steps} steps")


async def run_agent(state: dict, INSTRUCTIONS: str):
    if state["phase"] != "done":
        state["status"] = "running"
        save_state(state)
    
    while True:
    
        if state["phase"] == "call_llm":
            handle_llm_phase(state, INSTRUCTIONS)
            

        elif state["phase"] == "execute_tools":
            handle_tool_phase(state)
            
        elif state["phase"] == "done":
            return state["final_output"]
        
        else:
            raise ValueError(
                f"Unknown phase: {state["phase"]}"
            )