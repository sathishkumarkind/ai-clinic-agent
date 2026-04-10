from pathlib import Path
import sys
import os
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(override=True)
from agents.booking_agent import create_initial_state, process_message

def test_full_flow():
    print("--- STARTING FULL FLOW TEST (GROQ) ---")
    state = create_initial_state()
    tid = "test_flow_groq"
    
    # 1. Greeting
    state = process_message(state, "Hi", thread_id=tid)
    print(f"Bot 1: {state['messages'][-1]['content'][:100]}...")
    
    # 2. Select Speciality
    # We choose something that requires AI extraction if possible, or just click
    state = process_message(state, "I need a Dermatologist", thread_id=tid)
    print(f"Bot 2: {state['messages'][-1]['content'][:100]}...")
    print(f"Stage: {state['stage']}")
    
    # 3. Confirm Doctor
    state = process_message(state, "Yes, proceed", thread_id=tid)
    print(f"Bot 3: {state['messages'][-1]['content'][:100]}...")
    print(f"Stage: {state['stage']}")
    
    # 4. Select Date
    state = process_message(state, "Tomorrow", thread_id=tid)
    print(f"Bot 4: {state['messages'][-1]['content'][:100]}...")
    print(f"Stage: {state['stage']}, Date: {state.get('selected_date')}")
    
    # 5. Select Slot
    # Let's assume there are slots. We pick '10:00 AM'
    state = process_message(state, "10:00 AM", thread_id=tid)
    print(f"Bot 5: {state['messages'][-1]['content'][:100]}...")
    print(f"Stage: {state['stage']}, Slot: {state.get('selected_slot')}")
    
    # 6. Collect Details (Testing Groq Extraction)
    state = process_message(state, "My name is John Doe and my phone is 9876543210", thread_id=tid)
    print(f"Bot 6: {state['messages'][-1]['content'][:100]}...")
    print(f"Stage: {state['stage']}, Name: {state.get('customer_name')}, Phone: {state.get('customer_phone')}")

if __name__ == "__main__":
    test_full_flow()
