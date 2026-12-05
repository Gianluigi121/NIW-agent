from dotenv import load_dotenv
import json
import os
from openai import AsyncOpenAI
import asyncio
from openai.types.responses import ResponseFunctionToolCall
from tavily import AsyncTavilyClient

load_dotenv()
client = AsyncOpenAI()
search_client = AsyncTavilyClient(api_key=os.environ["TAVILY_API_KEY"])

MODEL = "gpt-6-luna"  # low-cost model, good for development

RESEARCHER_INSTRUCTIONS = """
You are an academic researcher profile agent.

Your objective is to investigate a researcher and
collect evidence of their academic and professional
background.

The user will provide an author name, a known paper
title, and optionally an institutional affiliation.

Research the following information:

1. Researcher identity
   - Full name
   - Verify the researcher authored the provided paper
   - Distinguish researchers with similar names

2. Professional background
   - Current position
   - Current institutional affiliation
   - Affiliation at the time of the provided publication
   - Country

3. Academic profile
   - Research interests
   - Total citation count
   - h-index
   - Notable publications

4. Professional achievements
   - Academic awards
   - Leadership positions
   - Professional recognition
   - Other significant achievements

5. Academic and professional significance
   - Summarize the research and its significance, with evidence
   
Rules:
- Give a source URL for every claim.
- Never guess. Write "Not found" if you can't verify something.
- Do not merge people with similar names. Say if identity is uncertain.
"""



# Define the tool function
async def web_search(query: str) -> str:
    print(f'web search query is {query}')
    
    response = await search_client.search(
        query=query,
        search_depth="basic",
        max_results=5
    )

    # Each result has a title, url and content snippet
    return json.dumps(response["results"])

    

# Define a tool schema for LLM interpretation
TOOLS = [
    {
        "type": "function",
        "name": "web_search",
        "description": "Search for information about a researcher.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query"
                }
            },
            "required": ["query"],
            "additionalProperties": False
        },
        "strict": True
    }
]


# Define tool registry to map tool name (given by LLM) to the actual function
tool_registry = {
    "web_search": web_search
}


async def execute_tool(call: ResponseFunctionToolCall) -> dict:
    try:
        name = call.name
        arguments = json.loads(call.arguments)
        function = tool_registry[name]
        result = await function(**arguments) # convert json string to a dict
    except Exception as e:
        result = f'Tool error: {type(e).__name__}: {e}'
        print(result)
    
    
    return {
        "type": "function_call_output",
        "output": result, 
        "call_id": call.call_id
    }


async def run_agent(user_input: str, max_steps: int=10):
    history = [
        {
            "role": "user",
            "content": user_input
        }
    ]
    
    for i in range(max_steps):
        response = await client.responses.create(
                    model = MODEL, 
                    instructions = RESEARCHER_INSTRUCTIONS,
                    input = history,
                    tools = TOOLS,
                    store = False,
                    # needed to pass reasoning back to the model when store=False
                    include = ["reasoning.encrypted_content"]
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
    
    raise RuntimeError("Finish the loop without the answer")
    
    
if __name__ == "__main__":
    question = """
    Author name: <researcher name>
    Known paper title: <paper title>
    Affiliation (optional): <institution>
    """
    print(asyncio.run(run_agent(question)))
    