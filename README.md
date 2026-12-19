# Memora AI 🧠
### A Long-Term Memory AI Customer Support Agent

Memora AI is an intelligent customer support agent that remembers customer interactions, previous support tickets, troubleshooting history, and successful solutions.

Our goal is to eliminate the frustration of customers repeatedly explaining the same problem.

## 🚀 Key Features

- **Long-Term Memory:** Remembers relevant information from previous support conversations.
- **Smart Support:** Uses previous solutions to guide current troubleshooting.
- **Ticket Management:** Creates, tracks, updates, and resolves support tickets.
- **Customer Isolation:** Maintains separate memory and support history for each customer.
- **Memory Dashboard:** Allows users to view, search, edit, and invalidate stored memories.
- **Fallback Support:** Provides ticket-history-based responses when the AI service is unavailable.

## 🛠️ Technology Stack

- Python
- Streamlit
- Groq API
- Hindsight AI Memory
- SQLite

## 🏗️ Project Structure

- `app.py` – Streamlit application interface
- `agent.py` – AI support agent logic
- `memory.py` – Long-term memory integration
- `tickets.py` – Support ticket management
- `requirements.txt` – Python dependencies

## ⚙️ Setup Instructions

1. Clone the repository:

   ```bash
   git clone https://github.com/Chandana-Bacha/Memora-AI.git
   cd Memora-AI
   ```

2. Create a virtual environment:

   ```bash
   py -m venv venv
   ```

3. Activate it on Windows:

   ```bash
   .\venv\Scripts\Activate.ps1
   ```

4. Install dependencies:

   ```bash
   py -m pip install -r requirements.txt
   ```

5. Create a `.env` file with your own API credentials:

   ```env
   GROQ_API_KEY=your_groq_api_key
   HINDSIGHT_BASE_URL=your_hindsight_base_url
   HINDSIGHT_API_KEY=your_hindsight_api_key
   ```

6. Run the application:

   ```bash
   py -m streamlit run app.py
   ```

## 💡 Example Use Case

A customer previously experienced a Wi-Fi issue that was resolved by updating the Wi-Fi adapter driver.

When the customer reports another Wi-Fi issue, Memora can recall that successful solution while checking the current ticket to avoid repeating unsuccessful troubleshooting steps.

## 👥 Our Team

Built collaboratively by our team to demonstrate how long-term AI memory can improve customer support experiences.

## 🔮 Future Improvements

- More advanced memory retrieval
- Additional AI model providers
- Improved analytics and reporting
- Integration with external customer support platforms