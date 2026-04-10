# agents/booking_agent.py - LangGraph agent implementation

from typing import TypedDict, Annotated, List, Optional
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.types import Command, interrupt
from openai import OpenAI
import os
import json
from dotenv import load_dotenv
from services.doctor_service import get_specialities_list, get_doctor_info, generate_time_slots
from services.booking_service import get_available_slots, confirm_booking

load_dotenv(override=True)
# Module-level variables are initialized using os.getenv in call_llm for live-toggles

class BookingState(TypedDict):
    """State for the booking conversation."""
    # Use Annotated with add_messages so LangGraph manages the history
    messages: Annotated[List[dict], add_messages]
    stage: str                                    # current flow stage
    selected_speciality: Optional[str]           # Chosen medical specialty
    selected_doctor: Optional[dict]              # Selected doctor details
    selected_date: Optional[str]                 # Appointment date
    selected_slot: Optional[str]                 # Time slot
    customer_name: Optional[str]                 # Customer name
    customer_phone: Optional[str]                # Customer phone
    booking_id: Optional[str]                    # Confirmation ID
    available_options: List[str]                 # UI options

def create_initial_state():
    """Create initial state for the conversation."""
    return {
        "messages": [],
        "stage": "greeting",
        "selected_speciality": None,
        "selected_doctor": None,
        "selected_date": None,
        "selected_slot": None,
        "customer_name": None,
        "customer_phone": None,
        "booking_id": None,
        "available_options": []
    }

def call_llm(
    system_prompt: str,
    user_prompt: str,
    *,
    model: Optional[str] = None,
    temperature: float = 0,
    max_tokens: int = 500,
    response_format: Optional[dict] = None
) -> str:
    """Centralized helper for all LLM calls with USE_AI and Explicit Provider check."""
    # Check if AI usage is enabled at all
    if os.getenv("USE_AI", "true").lower() != "true":
        return ""
        
    # Get provider from environment
    provider = os.getenv("AI_PROVIDER", "OPENAI").upper()
    
    try:
        if provider == "GROQ":
            key = os.getenv("GROQ_API_KEY")
            if not key:
                print("SYSTEM: GROQ_API_KEY is missing!")
                return ""
            dynamic_client = OpenAI(api_key=key, base_url="https://api.groq.com/openai/v1")
            active_model = model or "llama-3.3-70b-versatile"
        else:
            key = os.getenv("OPENAI_API_KEY")
            if not key:
                print("SYSTEM: OPENAI_API_KEY is missing!")
                return ""
            dynamic_client = OpenAI(api_key=key)
            active_model = model or "gpt-4o-mini"

        print(f"DEBUG: Calling {provider} API using model: {active_model}")

        args = {
            "model": active_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_format:
            args["response_format"] = response_format
            
        response = dynamic_client.chat.completions.create(**args)
        return response.choices[0].message.content
    except Exception as e:
        print(f"LLM call error ({provider}): {e}")
        return ""

# Graph Nodes
def greeting_node(state: BookingState):
    """Initial greeting node."""
    msg = "Welcome to the Clinic Booking Assistant! 🏥 I can help you find the right specialist and book an appointment in seconds. How can I help you today?"
    return {
        "messages": [{"role": "assistant", "content": msg}],
        "stage": "select_speciality",
        "available_options": get_specialities_list()
    }

def select_speciality_node(state: BookingState):
    """Wait for user to select a speciality."""
    specialities = get_specialities_list()
    msg = f"We have the following specialities available:\n" + "\n".join([f"- {s}" for s in specialities]) + "\n\nWhich one would you like to consult?"
    user_input = interrupt({"content": msg, "available_options": specialities})
    
    use_ai = os.getenv("USE_AI", "true").lower() == "true"
    selected = None
    
    if use_ai:
        # PURE AI MODE
        system_prompt = f"Extract speciality from: {', '.join(specialities)}. JSON: {{\"speciality\": \"name\" or null}}."
        llm_res = call_llm(system_prompt, user_input, response_format={"type": "json_object"})
        try:
            parsed = json.loads(llm_res)
            selected = parsed.get("speciality")
            if selected and selected not in specialities:
                selected = next((s for s in specialities if s.lower() in selected.lower()), None)
        except:
            selected = None
    else:
        # PURE FALLBACK MODE
        selected = next((s for s in specialities if s.lower() == user_input.strip().lower()), None)
            
    if selected:
        return {"selected_speciality": selected, "stage": "select_doctor"}
    else:
        if any(word in user_input.lower() for word in ["cancel", "bye"]):
            return {"stage": "cancelled"}
        return {
            "messages": [{"role": "assistant", "content": f"I couldn't find a match for '{user_input}'. Please pick a specialty."}],
            "stage": "select_speciality" 
        }

def select_doctor_node(state: BookingState):
    """Handle doctor confirmation."""
    spec = state.get("selected_speciality")
    doctor = get_doctor_info(spec)
    if not doctor:
        return {"stage": "select_speciality", "messages": [{"role": "assistant", "content": f"Sorry, I couldn't find a doctor for {spec}."}]}
        
    msg = f"I've found **{doctor['doctor_name']}**, our **{doctor['speciality']}**. \n\nOffice Hours: `{doctor['office_timing']}`\n\nProceed with this doctor?"
    
    confirm_text = interrupt({"content": msg, "available_options": ["Yes, proceed", "No, go back"]})
    
    if any(x in confirm_text.lower() for x in ["yes", "proceed", "ok"]):
        return {"selected_doctor": doctor, "stage": "select_date"}
    return {"stage": "select_speciality", "selected_speciality": None}

def select_date_node(state: BookingState):
    """Wait for date selection."""
    msg = "Which date would you like to book?"
    user_input = interrupt({"content": msg, "available_options": ["Today", "Tomorrow"]})
    
    use_ai = os.getenv("USE_AI", "true").lower() == "true"
    import datetime
    today_dt = datetime.date.today()
    selected_date = None
    
    if use_ai:
        # PURE AI MODE
        today_str = today_dt.strftime("%Y-%m-%d")
        system = f"Convert to YYYY-MM-DD. Today is {today_str}. JSON: {{\"date\": \"...\"}}"
        llm_res = call_llm(system, user_input, response_format={"type": "json_object"})
        try:
            selected_date = json.loads(llm_res).get("date")
        except:
            selected_date = None
    else:
        # PURE FALLBACK MODE
        ui_input = user_input.strip().lower()
        if ui_input == "today":
            selected_date = today_dt.strftime("%Y-%m-%d")
        elif ui_input == "tomorrow":
            selected_date = (today_dt + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        
    if selected_date:
        return {"selected_date": selected_date, "stage": "select_slot"}
    
    return {
        "messages": [{"role": "assistant", "content": f"I couldn't understand '{user_input}'. Please provide a valid date."}],
        "stage": "select_date"
    }

def select_slot_node(state: BookingState):
    """Wait for slot choice."""
    doc = state.get("selected_doctor")
    if not doc: return {"stage": "select_doctor"}
    
    slots = get_available_slots(doc["doctor_id"], doc["office_timing"])
    selected_slot = interrupt({"content": f"Pick a slot for {state['selected_date']}", "available_options": slots})
    
    matched = next((s for s in slots if s.lower() in selected_slot.lower()), None)
    if matched:
        return {"selected_slot": matched, "stage": "collect_details"}
    return {"stage": "select_slot", "messages": [{"role": "assistant", "content": "Invalid slot."}]}

def collect_details_node(state: BookingState):
    """Collect contact info."""
    use_ai = os.getenv("USE_AI", "true").lower() == "true"
    
    if use_ai:
        msg = "Please provide your **Full Name** and **Phone Number**."
        details = interrupt({"content": msg, "available_options": []})
        system = "Extract name/phone. JSON: {\"name\": \"...\", \"phone\": \"...\"}"
        try:
            parsed = json.loads(call_llm(system, details, response_format={"type": "json_object"}))
            name = parsed.get("name")
            phone = parsed.get("phone")
        except:
            name, phone = None, None
    else:
        msg = "Please provide your **Full Name / Phone Number**"
        details = interrupt({"content": msg, "available_options": []})
        import re
        parts = re.split(r'[/,]', details)
        if len(parts) >= 2:
            name = parts[0].strip()
            phone = re.sub(r'\D', '', parts[1].strip())
        else:
            name, phone = None, None
            
    if name and phone:
        return {"customer_name": name, "customer_phone": phone, "stage": "confirm"}
        
    return {
        "messages": [{"role": "assistant", "content": "I couldn't quite catch those details. Please provide them in the requested format."}],
        "stage": "collect_details"
    }

def confirm_node(state: BookingState):
    """Finalize booking."""
    try:
        bid = confirm_booking(state["selected_doctor"]["doctor_id"], state["customer_name"], state["customer_phone"], state["selected_slot"], state["selected_date"])
        return {"messages": [{"role": "assistant", "content": f"Confirmed! ID: {bid}"}], "booking_id": bid, "stage": "completed"}
    except Exception as e:
        return {"messages": [{"role": "assistant", "content": str(e)}], "stage": "collect_details"}

def completed_node(state: BookingState): return {"stage": "completed"}
def cancelled_node(state: BookingState): return {"stage": "cancelled", "messages": [{"role": "assistant", "content": "Cancelled."}]}

# Process logic
def process_message(state: BookingState, user_message: str, thread_id: str = "default_session") -> BookingState:
    # Live reload environment variables
    from dotenv import load_dotenv
    load_dotenv(override=True)
    
    config = {"configurable": {"thread_id": thread_id}}
    
    current_state = booking_graph.get_state(config)
    
    if current_state.tasks and current_state.tasks[0].interrupts:
        # Resume. Command(resume=) will return THIS value from interrupt()
        result = booking_graph.invoke(Command(resume=user_message), config=config)
    else:
        # Start or continue. 
        # Pass the input as a dict containing ONLY the new messages
        # This works because of Annotated add_messages
        initial_input = {"messages": [{"role": "user", "content": user_message}]}
        if not state.get("messages"):
             # For the very first message "Hi", we can just pass it
             result = booking_graph.invoke(initial_input, config=config)
        else:
             # Just pass the new message
             result = booking_graph.invoke(initial_input, config=config)

    # Sync result back to session
    snapshot = booking_graph.get_state(config)
    if snapshot.tasks and snapshot.tasks[0].interrupts:
        val = snapshot.tasks[0].interrupts[0].value
        msg = val.get("content", "") if isinstance(val, dict) else str(val)
        opts = val.get("available_options", []) if isinstance(val, dict) else []
        
        # Correctly handle both dict and BaseMessage objects
        if result.get("messages"):
            last_msg = result["messages"][-1]
            # Handle LangChain message objects (AIMessage, etc.)
            last_role = getattr(last_msg, "type", None) or last_msg.get("role")
            last_content = getattr(last_msg, "content", None) or last_msg.get("content")
            
            if last_role != "assistant" or last_content != msg:
                result.setdefault("messages", []).append({
                    "role": "assistant", 
                    "content": msg,
                    "options": opts
                })
            else:
                # Update options on the existing message
                if isinstance(last_msg, dict):
                    last_msg["options"] = opts
                else:
                    # For objects, we store options in additional_kwargs if needed, 
                    # but for our result dict we can just replace it
                    result["messages"][-1] = {
                        "role": "assistant",
                        "content": msg,
                        "options": opts
                    }
        else:
            result["messages"] = [{
                "role": "assistant", 
                "content": msg,
                "options": opts
            }]
            
        result["available_options"] = opts
    return result

def dynamic_router(state: BookingState):
    return state.get("stage", "greeting")

from langgraph.checkpoint.memory import MemorySaver
def build_booking_graph():
    wf = StateGraph(BookingState)
    nodes = ["greeting", "select_speciality", "select_doctor", "select_date", "select_slot", "collect_details", "confirm", "completed", "cancelled"]
    for n in nodes: wf.add_node(n, globals()[f"{n}_node"])
    wf.set_entry_point("greeting")
    for n in nodes:
        if n not in ["completed", "cancelled"]:
            wf.add_conditional_edges(n, dynamic_router, {x: x for x in nodes})
    wf.add_edge("completed", END)
    wf.add_edge("cancelled", END)
    return wf.compile(checkpointer=MemorySaver())

booking_graph = build_booking_graph()