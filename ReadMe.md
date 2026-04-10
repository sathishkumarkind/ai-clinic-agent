# 🏥 CarePlus Clinic Agent

An advanced, AI-powered medical appointment booking agent built with **LangGraph**, **Streamlit**, and **SQLite**. This agent provides a seamless, conversational experience for finding specialists and booking appointments, with built-in resilience for API outages.

---

## 🚀 Key Features

- **State-of-the-Art Orchestration**: Powered by `LangGraph` for robust, stateful conversation management.
- **Multi-Provider AI Support**: Seamlessly switch between **OpenAI** (GPT-4o-mini) and **Groq** (Llama 3.3) to leverage free tiers or high-performance models.
- **Resilient "Offline-First" Logic**: Integrated manual fallbacks allow the bot to function perfectly even if AI quotas are exceeded.
- **Dynamic UI Buttons**: Context-aware buttons for specialty selection, date picking, and slot booking.
- **Real-time Progress Tracking**: Sidebar indicators showing exactly where you are in the booking funnel.
- **SQLite Integration**: Persistent storage for doctor schedules and confirmed bookings.

---

## 🛠️ Installation & Setup

### 1. Environment Preparation
```bash
# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate
```

**2. Install Core Dependencies**
Navigate to the module directory and install the required Python packages:

```bash
# If running from the root directory:
pip install -r clinic-agent/requirements.txt
```

> **⚠️ Troubleshooting `pygraphviz` (macOS Users)**
> 
> LangGraph dependencies sometimes require `pygraphviz`. If you encounter a build error while installing `pygraphviz`, you need to configure Graphviz using Homebrew appropriately:
> 
> ```bash
> # 1. Install graphviz using Homebrew
> brew install graphviz
> 
> # 2. Install pygraphviz explicitly with C/C++ build flags mapped to the Homebrew directory
> pip install pygraphviz \
>   --config-settings="--global-option=build_ext" \
>   --config-settings="--global-option=-I$(brew --prefix graphviz)/include" \
>   --config-settings="--global-option=-L$(brew --prefix graphviz)/lib"
> ```
> Once installed, you can safely re-run the `pip install -r requirements.txt` command.

Create a `.env` file in the project root with the following keys:

```ini
# --- Core API Keys ---
OPENAI_API_KEY=your_openai_key
GROQ_API_KEY=your_groq_key

# --- AI Control Flags ---
# Set to 'true' for AI parsing, 'false' for 100% deterministic/manual mode
USE_AI=true

# Set to 'OPENAI' or 'GROQ'
AI_PROVIDER=GROQ
```

---

## ⚙️ How it Works

### AI vs. Manual Mode
The agent is designed to be highly reliable. If `USE_AI` is enabled, it uses structured LLM calls to extract dates, names, and specialties. If the AI is disabled or fails, the bot automatically presents **Manual Fallbacks**:
- **Specialties**: Uses exact button matching.
- **Dates**: Uses local Python logic for "Today" and "Tomorrow".
- **Contact Details**: Supports a simple `Name / Phone` syntax (e.g., `John Doe / 9876543210`).

## ⚙️ Configuration

Ensure you create a `.env` file in the root of your project directory and add all necessary environment variables (e.g., API keys). 

```env
OPENAI_API_KEY=your_openai_api_key_here
```

## 🏃‍♂️ Running the Application

To start the local Streamlit development server, run the following command (replace `app.py` with your main script file name if it differs):


### Conversation Flow
The agent follows a strict graph-based flow:
1. **Greeting** ➡️ 2. **Select Speciality** ➡️ 3. **Confirm Doctor** ➡️ 4. **Select Date** ➡️ 5. **Select Slot** ➡️ 6. **Collect Details** ➡️ 7. **Final Confirmation** (🎉 Balloons!)

---

## 🏃‍♂️ Running the App

To launch the interface, run the following command from the project root:

```bash
streamlit run app.py
```

---

## 🧪 Testing

We have built-in testing scripts to verify the flow without the UI:

- **Quick Health Check**: `python test/test_agent.py`
- **Full Groq Flow Simulation**: `python test/verify_groq_flow.py`
- **Service Validation**: `python test/test_service.py`

---

## 📁 Project Structure

- `agents/`: LangGraph definitions and LLM parsing logic.
- `data/`: SQLite database initialization and direct query logic.
- `services/`: Business logic for doctor info and booking confirmations.
- `ui/`: Streamlit presentation layer and session state handling.
- `test/`: Automated verification scripts.
