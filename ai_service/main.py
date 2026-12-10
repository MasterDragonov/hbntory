from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# used to run Google ADK
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai.types import Content, Part

# import inventory agent
from agents.InventoryAgent import inventory_agent

# initialise FastAPI web application
app = FastAPI(title="Inventory AI agent")

# cross origin resource sharing so frontend pages on other ports can send requests to API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# initialise Google ADK runner
runner = Runner(
    agent=inventory_agent,
    app_name="inventory_app",
    session_service=InMemorySessionService(),
    auto_create_session=True,
)


class QueryRequest(BaseModel):
    # JSON format of users input question
    question: str

count = 0

# sends user's question to runner and returns agent's reply
async def ask_inventory_agent(question: str) -> str:
    # create a new id for each session
    global count
    count += 1
    session_id = str(count)

    # grab user input, wrap into msg with user as sender
    msg = Content(role="user", parts=[Part(text=question)])
    reply = ""
    
    try:
        # starts running agent, listens to each step one by one without blocking FastAPI
        async for step in runner.run_async(
            user_id="user",
            session_id=session_id,
            new_message=msg,):

            # only collects text from final response
            if (step.is_final_response() and step.content is not None
                and step.content.parts is not None):
                    # add all parts into reply
                    for part in step.content.parts:
                        if part.text is not None:
                            reply += part.text

        return reply
    
    except Exception:
        raise RuntimeError("Agent failed")


# receives user questions via HTTP POST and returns agent reply
@app.post("/query")
async def query_inventory(request: QueryRequest):
    # blank or white space
    if not request.question.strip():
        return {"answer": "Please enter a question."}
    # send question to agent hten return response
    answer = await ask_inventory_agent(request.question.strip())
    return {"answer": answer}
    