import asyncio
import json

from dotenv import load_dotenv
from openai import AsyncOpenAI
from openai.types.responses import ResponseFunctionToolCall

from hooks import trigger_hook
from tools import TOOLS, tool_registry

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
    except Exception as e:
        result = f"Tool error: {type(e).__name__}: {e}"
        print(result)

    return {
        "type": "function_call_output",
        "output": result,
        "call_id": call.call_id
    }


async def run_agent(instructions: str, user_input: str, max_steps: int = 10):
    history = [
        {
            "role": "user",
            "content": user_input
        }
    ]

    for step in range(max_steps):
        response = await client.responses.create(
            model=MODEL,
            instructions=instructions,
            input=history,
            tools=TOOLS,
            store=False,
            # needed to pass reasoning back to the model when store=False
            include=["reasoning.encrypted_content"]
        )

        # Append LLM response for tool use
        history.extend(response.output)

        tool_calls = [
            item for item in response.output if item.type == "function_call"
        ]

        if not tool_calls:
            return response.output_text

        tool_outputs = await asyncio.gather(
            *(execute_tool(call) for call in tool_calls)
        )

        # Append tool output
        history.extend(tool_outputs)

    raise RuntimeError(f"No final answer after {max_steps} steps")
