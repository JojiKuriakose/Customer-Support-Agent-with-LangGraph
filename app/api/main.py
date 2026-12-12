from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from langgraph.types import Command
from app.agent.graph import graph
from app.guardrails.rails import  input_guard, output_guard
from contextlib import asynccontextmanager
from app.store.db import close_pool

app=FastAPI(title="Ecommerce Support Agent", version="0.1.0")

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    close_pool()

class ChatRequest(BaseModel):
    customer_id: str = Field(min_length=3, max_length=100)
    message: str = Field(min_length=1, max_length=4000)
    order_id: str | None = None
    thread_id: str | None = None
    
class ApprovalRequest(BaseModel):
    thread_id: str
    decision: str = Field(pattern="^(approve|reject)$")

@app.get("/health")
def health(): return {"status":"ok"}

@app.post("/chat")
def chat(req: ChatRequest):
    #allowed, cleaned=check_input_with_nemo(req.message)
    passed,  answer = input_guard(req.message)
    if  passed is False: 
        return {"answer":answer, "blocked":True}
    thread=req.thread_id
    config={"configurable":{"thread_id":thread}}
    result=graph.invoke({"customer_id":req.customer_id,"message":answer,"order_id":req.order_id}, config=config)
    if result.get("memory_context") is not None:
        graph_answer=result.get("memory_context")
    elif result.get("answer") is None:
        graph_answer="I couldn't complete that request."
    else:
        graph_answer=result.get("answer")
    checked, valid_answer=output_guard(req.message, graph_answer)
    if checked is False: 
        return {"answer":valid_answer, "blocked":True}
    pending=result.get("__interrupt__", ())
    approval_payload=[getattr(item, "value", str(item)) for item in pending]
    return {"answer":valid_answer,"thread_id":thread,"sources":result.get("sources",[]),"tool_result":result.get("tool_result"),"pending_approval":bool(pending),"approval_request":approval_payload}

@app.post("/approve")
def approve(req: ApprovalRequest):
    config={"configurable":{"thread_id":req.thread_id}}
    try:
        result=graph.invoke(Command(resume=req.decision), config=config)
    except Exception as exc:
        raise HTTPException(400, f"Could not resume approval: {exc}") from exc
    return {"answer":result.get("answer", "Approval workflow resumed."),"tool_result":result.get("tool_result")}
