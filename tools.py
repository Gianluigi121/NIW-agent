import json
import os
import asyncio

from dotenv import load_dotenv
from tavily import AsyncTavilyClient

# Must run before the Tavily client is created, so the key is in os.environ
load_dotenv()
search_client = AsyncTavilyClient(api_key=os.environ["TAVILY_API_KEY"])


# Define the tool function - Naive Version
# async def web_search(query: str) -> str:
#     print(f"web search query is {query}")

#     response = await search_client.search(
#         query=query,
#         search_depth="basic",
#         max_results=5
#     )

#     # Each result has a title, url and content snippet
#     return json.dumps(response["results"])


# Implement Retry 
async def web_search(query: str) -> str:
    max_attempt = 3
    
    for attempt in range(max_attempt):
        try: 
            respnose = await search_client.search(
                query=query,
                search_depth="basic",
                max_results=5
            )
        except (ConnectionError, TimeoutError) as e:
            if attempt == max_attempt-1:
                raise
            
            await asyncio.sleep(2)




# Define a tool schema for LLM interpretation
TOOLS = [
    {
        "type": "function",
        "name": "web_search",
        "description": "Search the web for academic information.",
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
