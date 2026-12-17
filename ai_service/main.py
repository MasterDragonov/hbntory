import uuid
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# used to run Google ADK
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai.types import Content, Part

from InventoryAgent import agent

# initialise FastAPI web application
app = FastAPI(title="Inventory AI agent")

# allow requests from frontends on other ports
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# initialise Google ADK runner
runner = Runner(
    agent=agent,
    app_name="inventory_app",
    session_service=InMemorySessionService(),
    auto_create_session=True,
)


class QueryRequest(BaseModel):
    # JSON format of users input question
    question: str


# sends user's question to runner and returns agent's reply
async def ask_inventory_agent(question: str) -> str:
    # wraps question as a user message
    msg = Content(role="user", parts=[Part(text=question)])
    reply = ""
    
    try:
        # run the agent and listen for its reply
        async for step in runner.run_async(
            user_id="user",
            session_id=str(uuid.uuid4()),
            new_message=msg,):

            # collects all text from final response
            if (step.is_final_response() and step.content and step.content.parts):
                    for part in step.content.parts:
                        if part.text:
                            reply += part.text

        return reply
    
    except Exception:
        raise RuntimeError("Agent failed")


# receives user questions via HTTP POST and returns agent reply
@app.post("/query")
async def query_inventory(request: QueryRequest):
    question = request.question.strip()
    if not question:
        return {"answer": "Please enter a question."}
    return {"answer": await ask_inventory_agent(question)}