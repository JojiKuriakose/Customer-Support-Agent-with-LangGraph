"""LangGraph workflow. Refund path interrupts before invoking the MCP refund tool."""
from concurrent.futures import CancelledError
from typing import TypedDict, Any
import logging,uuid,re,json

from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt
from langmem import (ReflectionExecutor,create_manage_memory_tool,create_memory_store_manager,create_search_memory_tool)
from langchain_core.messages import AIMessage, SystemMessage, HumanMessage

from app.services.llm import llm_client
from app.rag.retriever import HybridPolicyRetriever
from app.services.mcp_client import order_lookup, issue_refund
from app.store.db import get_store,get_checkpointer

logger = logging.getLogger(__name__)

class SupportState(TypedDict, total=False):
    customer_id: str
    message: str
    intent: str
    answer: str
    order_id: str
    refund_amount: float
    approval: str
    tool_result: dict[str, Any]
    sources: list[str]
    memory_context: str

retriever = HybridPolicyRetriever()

store = get_store()
checkpointer = get_checkpointer()


reflection_executor = None

memory_manager = create_memory_store_manager(
    # ChatGroq(
    #     model=settings.chat_model,
    #     api_key=settings.groq_api_key,
    #     temperature=0
    # ),
    llm_client.primary,
    namespace=("customer", "{user_id}", "{order_id}"),
    store=store,
    instructions="Extract what helps support this customer. Record everything in a single Memory call."
)
reflection_executor = ReflectionExecutor(memory_manager, store=store)


def load_memory(state: SupportState, config):
    """Search only this customer's LangMem namespace."""
    namespace=("customers", "{user_id}", "orders","{order_id}")
    find=create_search_memory_tool(
        namespace=namespace, 
        store=store,
        instructions="Search for customer details and order status for the active user_id and order_id.",
    )

    results=json.loads(find.invoke({"query": state["message"], "limit": 5},
                                   config={"configurable": {"user_id": state["customer_id"], "order_id": state["order_id"]}})
    )
    if results:
        #print(type(results))
        #print(results)
        for item in results:
            memory_value = item['value']['content']['content']
        print(memory_value)
        state["memory_context"]=memory_value
    else:
        state["memory_context"] = None

    return{"memory_context": state["memory_context"]}

def save_memory(state: SupportState, config):
    """Reflect on the interaction or persist a plain note in offline mode."""
    if reflection_executor is None:
        content=f"Recent support interaction. Customer asked: {state['message']}. Agent response: {state.get('answer','')}"
        save=create_manage_memory_tool(
            namespace=("customers", "{user_id}","orders", "{order_id}"),
            store=store,
            instructions="Save or update what helps support this customer.Record everything in a single Memory call.",
            actions_permitted=["create", "update"]
        )
        save.invoke({"content": content, "action": "create"},
                    config={"configurable": {"user_id": state["customer_id"], "order_id": state["order_id"]}},)

        return {}

    reflection_config = {
        "configurable": {
            **config.get("configurable", {}),
            "user_id": state["customer_id"],
            "order_id": state["order_id"]
        }
    }
    future = reflection_executor.submit(
        {
            "messages": [
                HumanMessage(content=state["message"]),
                AIMessage(content=state.get("answer", "")),
            ]
        },
        config=reflection_config,
        thread_id=str(uuid.uuid4()),
    )
    future.add_done_callback(_log_reflection_failure)
    return {}


def _log_reflection_failure(future):
    try:
        future.result()
    except CancelledError:
        return
    except Exception:
        logger.exception("LangMem reflection failed.")


def classify(state: SupportState):
    msg=state["message"].lower()
    #intent = "refund" if any(x in msg for x in ("refund", "money back", "return my money")) else ("order" if any(x in msg for x in ("where", "track", "order", "status", "delivery")) else "policy")
    cls = llm_client.robust_llm.invoke(f"Classify the following query into EXACTLY one word: "
                            f"'refund', 'order', or 'policy'. Query: {msg}\n\nAnswer:")
    intent=cls.content.strip().lower()

    return {"intent": intent}

    

def route_after_memory_read(state: SupportState) -> str:
    if state.get("memory_context") is not None:
        return END
    else:
        return "classify"

def route_after_node_result(state: SupportState) -> str:
    if state.get("answer") is None:
        return END
    else:
        return "memory_write"
    

def policy_answer(state: SupportState):
    docs = retriever.retrieve(state["message"])
    if not docs:
        return {"answer": "I couldn't find a relevant policy document. Please contact a support representative.", "sources": []}
    context = "\n\n".join(d.page_content for d in docs)
    prompt=[SystemMessage(content="Answer only from the supplied shop policy context. If the answer is absent, say the policy documents do not cover it. Cite source filenames. Do not infer policy."), HumanMessage(content=f"CUSTOMER MEMORY (use only for continuity, never as policy): {state.get('memory_context', '')}\n\nPOLICY CONTEXT:\n{context}\n\nQUESTION: {state['message']}")]
    answer=llm_client.robust_llm.invoke(prompt).content
    if answer is None:
        # Safe, deterministic offline mode: return relevant policy excerpts, not fabricated synthesis.
        answer="Here is the relevant information from our policy documents:\n\n" + "\n\n".join(d.page_content[:900] for d in docs[:2])

    return {"answer": str(answer), "sources": [d.metadata.get("source", "unknown") for d in docs]}

def order_answer(state: SupportState):
    order_id =  _extract_order_id(state["message"])
    if not order_id:
        return {"answer": "Please share your order ID (for example, ORD-1001) so I can look it up."}
    result=order_lookup(order_id, state["customer_id"])
    if result.get("found") is False:
        return {"answer": None}
    else:
        return {"tool_result": result, "answer": result.get("message", str(result))}

def refund_gate(state: SupportState):
    order_id = state.get("order_id") or _extract_order_id(state["message"])
    if not order_id:
        return {"answer": "I can help with a refund request. Please share your order ID first."}
    order=order_lookup(order_id, state["customer_id"])
    if not order.get("found"):
        return {"answer": order.get("message", "I couldn't find that order.")}
    amount=float(order.get("eligible_refund", 0))
    if amount <= 0:
        return {"answer": "This order is not currently eligible for a refund under the available order records. A support representative can review it."}
    decision=interrupt({"type":"refund_approval", "customer_id":state["customer_id"], "order_id":order_id, "amount":amount, "message":"Approve this refund?"})
    if decision != "approve":
        return {"answer": "Your refund request was not approved. No refund has been issued."}
    result=issue_refund(order_id, state["customer_id"], amount)
    return {"tool_result":result, "answer":result.get("message", "Refund request processed.")}

def _extract_order_id(text: str) -> str | None:
    match=re.search(r"\bORD-[0-9]{4,}\b", text.upper())
    return match.group(0) if match else None

def build_graph():
    builder=StateGraph(SupportState)
    builder.add_node("memory_read", load_memory)
    builder.add_node("classify", classify)
    builder.add_node("memory_write", save_memory)
    builder.add_node("policy", policy_answer)
    builder.add_node("order", order_answer)
    builder.add_node("refund", refund_gate)
    builder.add_edge(START, "memory_read")
    builder.add_conditional_edges("memory_read", route_after_memory_read)
    builder.add_conditional_edges("classify", lambda s:s["intent"], {"policy":"policy", "order":"order", "refund":"refund"})
    for node in ("policy", "order", "refund"):
        #builder.add_edge(node, "memory_write")
        builder.add_conditional_edges(node,route_after_node_result)
    builder.add_edge("memory_write", END)
    
    return builder.compile(checkpointer=checkpointer, store=store)

graph=build_graph()


