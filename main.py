import os
import uvicorn
import httpx
import json
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, ValidationError
from typing import Optional, List, Dict, Any, Union

# LangChain and Google Cloud imports
from langchain_google_vertexai import VertexAI
from langchain.agents import AgentExecutor, create_react_agent, Tool
from langchain_core.prompts import PromptTemplate
from langchain.tools import tool
from langchain_core.messages import AIMessage, HumanMessage

# --- CONFIGURATION ---
API_TOKEN = "$2a$10$GPMtNGque.nysN7puqv//OrKA8qZwTOYd/kl/UdH7ekQ3oC1/F5s."
API_BASE_URL = "https://api-admin-staging.opla-crm.com/api"
DEFAULT_MODEL_LLM = "gemini-1.5-flash"
PROJECT_ID = "quick-rag-creation-test"

# --- PYDANTIC ARGUMENT SCHEMAS (Unchanged) ---
class PhoneInput(BaseModel): phone: str; call_code: str; country_code: str; country_name: str
class CreateContactArgs(BaseModel): external_id: str; first_name: str; last_name: str; account_external_id: str; email: Optional[str] = None; phone_work: PhoneInput
class FindContactArgs(BaseModel): name: Optional[str] = None; email: Optional[str] = None; phone: Optional[str] = None
class ListContactsArgs(BaseModel): limit: int = Field(default=20); offset: int = Field(default=0)
class ListOpportunitiesArgs(BaseModel): sort_by: Optional[str] = Field(default=None); limit: Optional[int] = Field(default=None)
class CreateAccountArgs(BaseModel): name: str; external_id: str; long_name: Optional[str] = None; email: Optional[str] = None; phone: Optional[PhoneInput] = None
class CreateOpportunityArgs(BaseModel): name: str; account_id: str; external_id: str; date_open: str; date_closed: str; sale_process_stage: str

# --- AGENT TOOLS DEFINITION (Unchanged) ---
@tool
async def create_contact(tool_input: Union[dict, str]) -> str:
    """Creates a new contact. IMPORTANT: Before using this tool, you MUST first use the 'find_contact' tool with the user's email or phone to ensure the contact does not already exist. If a contact is found, inform the user and DO NOT proceed. This tool requires a unique 'external_id' for the new contact (e.g., 'CT005'), a 'first_name', 'last_name', 'account_external_id', and a complete 'phone_work' object. To get the 'account_external_id', you MUST use the 'search_accounts' tool first."""
    parsed_input = {}
    if isinstance(tool_input, str):
        try: parsed_input = json.loads(tool_input)
        except json.JSONDecodeError: return f"Error: Invalid JSON format: {tool_input}"
    else: parsed_input = tool_input
    try: args = CreateContactArgs.model_validate(parsed_input)
    except ValidationError as e: return f"Input validation error: {e}"
    print(f"--- Calling Create Contact Tool for: {args.first_name} {args.last_name} ---")
    headers = { "Authorization": f"Bearer {API_TOKEN}" }
    payload = args.model_dump(exclude_none=True)
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(f"{API_BASE_URL}/public/contacts", headers=headers, json=payload)
            response.raise_for_status()
            return f"Successfully created contact: {response.json()}"
    except Exception as e: return f"API Error: {e}"
@tool
async def create_account(tool_input: Union[dict, str]) -> str:
    """Creates a new company account. Requires 'name' and a unique 'external_id' at a minimum."""
    parsed_input = {}
    if isinstance(tool_input, str):
        try: parsed_input = json.loads(tool_input)
        except json.JSONDecodeError: return f"Error: Invalid JSON format: {tool_input}"
    else: parsed_input = tool_input
    try: args = CreateAccountArgs.model_validate(parsed_input)
    except ValidationError as e: return f"Input validation error: {e}"
    print(f"--- Calling Create Account Tool for: {args.name} ---")
    headers = { "Authorization": f"Bearer {API_TOKEN}" }
    payload = args.model_dump(exclude_none=True)
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(f"{API_BASE_URL}/public/accounts", headers=headers, json=payload)
            response.raise_for_status()
            return f"Successfully created account: {response.json()}"
    except Exception as e: return f"API Error: {e}"
@tool
async def create_opportunity(tool_input: Union[dict, str]) -> str:
    """Creates a new opportunity (deal). This tool has several required fields. You must ask the user for the opportunity's name, its unique external_id, the open date, the close date, and the sales stage. Crucially, it also requires the internal 'account_id' (UUID), NOT the external_id. To get the 'account_id', you MUST use the 'search_accounts' tool first and extract the 'id' field from the result."""
    parsed_input = {}
    if isinstance(tool_input, str):
        try: parsed_input = json.loads(tool_input)
        except json.JSONDecodeError: return f"Error: Invalid JSON format: {tool_input}"
    else: parsed_input = tool_input
    try: args = CreateOpportunityArgs.model_validate(parsed_input)
    except ValidationError as e: return f"Input validation error: {e}"
    print(f"--- Calling Create Opportunity Tool for: {args.name} ---")
    headers = { "Authorization": f"Bearer {API_TOKEN}" }
    payload = args.model_dump(exclude_none=True)
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(f"{API_BASE_URL}/public/opportunities", headers=headers, json=payload)
            response.raise_for_status()
            return f"Successfully created opportunity: {response.json()}"
    except Exception as e: return f"API Error: {e}"
@tool
async def search_accounts(query: str) -> str:
    """Searches for an account (company) by its exact name. Returns detailed information including the internal 'id' (a UUID) and the 'external_id'."""
    print(f"--- Calling Exact Account Search Tool with query: {query} ---")
    headers = { "Authorization": f"Bearer {API_TOKEN}" }
    params = {'name': query}
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{API_BASE_URL}/public/accounts", headers=headers, params=params)
            response.raise_for_status()
            all_accounts = response.json()
            return f"Found accounts: {json.dumps(all_accounts)}"
    except Exception as e: return f"API Error: {e}"
@tool
async def find_contact(tool_input: Union[dict, str]) -> str:
    """Searches for a specific contact by their name, email, or phone number. Use this to check if a contact already exists. NOTE: Due to an API bug, this tool cannot find contacts that were just created."""
    parsed_input = {}
    if isinstance(tool_input, str):
        try: parsed_input = json.loads(tool_input)
        except json.JSONDecodeError: return f"Error: Invalid JSON format: {tool_input}"
    else: parsed_input = tool_input
    try: args = FindContactArgs.model_validate(parsed_input)
    except ValidationError as e: return f"Input validation error: {e}"
    print(f"--- Calling Contact Finder Tool with: {args.model_dump(exclude_none=True)} ---")
    if sum(p is not None for p in [args.name, args.email, args.phone]) != 1: return "Error: You must provide exactly one of: name, email, or phone."
    headers = { "Authorization": f"Bearer {API_TOKEN}" }
    params = args.model_dump(exclude_none=True)
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{API_BASE_URL}/public/contacts", headers=headers, params=params)
            response.raise_for_status()
            response_data = response.json()
            if not response_data: return "No contacts found with that information."
            return f"Found contacts: {json.dumps(response_data)}"
    except Exception as e: return f"API Error: {e}"
@tool
async def list_all_contacts(tool_input: Union[dict, str]) -> str:
    """Lists all contacts in the CRM with pagination. Use 'limit' to set the page size and 'offset' to get the next page."""
    parsed_input = {}
    if isinstance(tool_input, str):
        if not tool_input: parsed_input = {}
        else:
            try: parsed_input = json.loads(tool_input)
            except json.JSONDecodeError: return f"Error: Invalid JSON format: {tool_input}"
    else: parsed_input = tool_input
    try: args = ListContactsArgs.model_validate(parsed_input)
    except ValidationError as e: return f"Input validation error: {e}"
    print(f"--- Calling List All Contacts Tool with: limit={args.limit}, offset={args.offset} ---")
    headers = { "Authorization": f"Bearer {API_TOKEN}" }
    params = {"limit": args.limit, "offset": args.offset}
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{API_BASE_URL}/public/contacts", headers=headers, params=params)
            response.raise_for_status()
            return f"Contact list page: {response.json()}"
    except Exception as e: return f"API Error: {e}"
@tool
async def list_all_opportunities(tool_input: Union[dict, str]) -> str:
    """Lists all opportunities (deals). Can optionally be sorted by a field ('sort_by') and limited to a certain number of results ('limit'). Common sort fields are 'close_won_value' and 'created_at'."""
    parsed_input = {}
    if isinstance(tool_input, str):
        if not tool_input: parsed_input = {}
        else:
            try: parsed_input = json.loads(tool_input)
            except json.JSONDecodeError: return f"Error: Invalid JSON format: {tool_input}"
    else: parsed_input = tool_input
    try:
        args = ListOpportunitiesArgs.model_validate(parsed_input)
    except ValidationError as e:
        return f"Input validation error: {e}"

    print(f"--- Calling List All Opportunities Tool with: sort_by={args.sort_by}, limit={args.limit} ---")
    headers = { "Authorization": f"Bearer {API_TOKEN}" }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{API_BASE_URL}/public/v1/opportunities", headers=headers)
            response.raise_for_status()
            opportunities = response.json()

            if args.sort_by:
                # THE FIX: A safer way to handle sorting with potentially missing values.
                def sort_key(opportunity):
                    value = opportunity.get(args.sort_by)
                    # Treat None or non-numeric values as the lowest possible value for sorting
                    if not isinstance(value, (int, float)):
                        return float('-inf')
                    return value
                
                opportunities.sort(key=sort_key, reverse=True)
            
            if args.limit:
                opportunities = opportunities[:args.limit]
            
            count = len(opportunities)
            return f"Found and processed {count} opportunities. Top result: '{opportunities[0].get('name')}'" if opportunities else "No opportunities found."
    except Exception as e:
        return f"API Error: {e}"
@tool
async def search_opportunities(query: str) -> str:
    """Searches for opportunities (deals) by a specific name, topic, or keyword."""
    print(f"--- Calling Opportunity Search Tool with query: {query} ---")
    headers = { "Authorization": f"Bearer {API_TOKEN}" }
    params = {'name': query}
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{API_BASE_URL}/public/v1/opportunities", headers=headers, params=params)
            response.raise_for_status()
            return f"Found opportunities: {response.json()}"
    except Exception as e: return f"API Error: {e}"

# --- FASTAPI APP ---
app = FastAPI(title="Multi-Agent OplaCRM")
class AskRequest(BaseModel):
    question: str
    model: Optional[str] = None
    chat_history: Optional[List[Dict[str, Any]]] = []
class Response(BaseModel):
    answer: str
@app.get("/")
async def read_root():
    return FileResponse('public/index.html')

@app.post("/ask", response_model=Response)
async def ask_agent(request: AskRequest):
    model_name = request.model or DEFAULT_MODEL_LLM
    print(f"--- Using model: {model_name} for this request ---")
    
    formatted_history = []
    if request.chat_history:
        for msg in request.chat_history:
            content = msg.get("content", "")
            if msg.get("role") == "user": formatted_history.append(HumanMessage(content=content))
            elif msg.get("role") == "ai": formatted_history.append(AIMessage(content=content))

    llm = VertexAI(model_name=model_name, project=PROJECT_ID, temperature=0)

    # --- 1. Define Tool Lists for each Specialist Agent ---
    contact_tools = [create_contact, find_contact, list_all_contacts, search_accounts]
    account_tools = [search_accounts, create_account]
    opportunity_tools = [search_opportunities, list_all_opportunities, create_opportunity, search_accounts]

    # --- 2. Create the Worker Agents ---
    # THE FIX: Added rules for progressive questioning and failure handling.
    worker_prompt_template = """You are a specialist assistant. Your job is to complete the request by following instructions and using your available tools.

IMPORTANT RULE 1: When you need more information to use a tool, ask for it in small, logical, user-friendly chunks. Start by asking for the most important information first (like a name and a company). Once you have that, you can perform initial steps (like searching) and ask for more technical details in a second step if needed. Do not overwhelm the user by asking for everything at once.

IMPORTANT RULE 2: If you try to use a tool and it returns an error, do not try the same tool with the same inputs again. Your Final Answer should be to inform the user about the error and ask them to verify the data or try again later.

You have access to the following tools:
{tools}
Use the following format:
Thought: you should always think about what to do
Action: the action to take, should be one of [{tool_names}]
Action Input: For tools that require a dictionary, this MUST be a valid, single-line, compact JSON string. For tools that take a simple string, this is just the string.
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)
Thought: I now know the final answer
Final Answer: the final answer to the original input question
CHAT HISTORY:
{chat_history}
Begin!
Request: {input}
Thought:{agent_scratchpad}"""
    worker_prompt = PromptTemplate.from_template(worker_prompt_template)
    
    contact_agent_runnable = create_react_agent(llm, contact_tools, worker_prompt)
    contact_agent_executor = AgentExecutor(agent=contact_agent_runnable, tools=contact_tools, verbose=True, handle_parsing_errors=True, max_iterations=15)
    
    account_agent_runnable = create_react_agent(llm, account_tools, worker_prompt)
    account_agent_executor = AgentExecutor(agent=account_agent_runnable, tools=account_tools, verbose=True, handle_parsing_errors=True, max_iterations=15)

    opportunity_agent_runnable = create_react_agent(llm, opportunity_tools, worker_prompt)
    opportunity_agent_executor = AgentExecutor(agent=opportunity_agent_runnable, tools=opportunity_tools, verbose=True, handle_parsing_errors=True, max_iterations=15)

    # --- 3. Create Wrapper Functions & Supervisor Tools ---
    async def run_agent(agent_executor: AgentExecutor, query: str, history: list) -> str:
        worker_input = {"input": query, "chat_history": history}
        result = await agent_executor.ainvoke(worker_input)
        return result.get("output", "Error: No output from specialist agent.")

    supervisor_tools = [
        Tool(
            name="Contact_Agent",
            func=None,
            coroutine=lambda q: run_agent(contact_agent_executor, q, formatted_history),
            description="Use for any request about CRM contacts (people). Examples: creating, finding, or listing contacts."
        ),
        Tool(
            name="Account_Agent",
            func=None,
            coroutine=lambda q: run_agent(account_agent_executor, q, formatted_history),
            description="Use for any request about CRM accounts (companies). Examples: searching for or creating a company."
        ),
        Tool(
            name="Opportunity_Agent",
            func=None,
            coroutine=lambda q: run_agent(opportunity_agent_executor, q, formatted_history),
            description="Use for any request about CRM opportunities (deals). Examples: searching for, listing, or creating deals."
        )
    ]

    # --- 4. Create the Supervisor Agent ---
    supervisor_prompt_template = """You are a project manager. Your job is to analyze the user's request, considering the entire chat history, and delegate to the correct specialist agent.
- If the latest request is a continuation of a conversation about contacts, route to 'Contact_Agent'.
- If the latest request is a continuation of a conversation about accounts, route to 'Account_Agent'.
- If the latest request is a continuation of a conversation about opportunities, route to 'Opportunity_Agent'.
- If it's a new topic, determine the subject (contacts, accounts, or opportunities) and route accordingly.
- For simple greetings, answer directly.
- Pass the latest user request string to the specialist agent.

You have access to the following tools:
{tools}
Use the following format:
Thought: Your reasoning for choosing the correct specialist agent based on the user's latest request and the chat history.
Action: The name of the agent to use, must be one of [{tool_names}].
Action Input: The user's most recent request as a single string.
Observation: The result from the specialist agent.
Thought: I have received the final answer from the specialist agent.
Final Answer: The specialist agent's final answer.
User's LATEST REQUEST:
{input}
CHAT HISTORY:
{chat_history}
Thought:{agent_scratchpad}"""
    
    supervisor_prompt = PromptTemplate.from_template(supervisor_prompt_template)
    supervisor_runnable = create_react_agent(llm, supervisor_tools, supervisor_prompt)
    supervisor_executor = AgentExecutor(agent=supervisor_runnable, tools=supervisor_tools, verbose=True, handle_parsing_errors=True)
    
    # --- 5. Invoke the Supervisor ---
    try:
        result = await supervisor_executor.ainvoke({
            "input": request.question,
            "chat_history": formatted_history
        })
        return Response(answer=result["output"])
    except Exception as e:
        print(f"An error occurred during agent execution: {e}")
        return Response(answer=f"Sorry, an error occurred while processing your request: {e}")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)