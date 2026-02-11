# Deep Agent + Skills App

A planning-first agent using Deep Agents with Skills on Azure OpenAI, with jupyter notebook and a Streamlit web UI.

---

## Setup

1. Create and activate a virtual environment:

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Configure `.env` with your Azure OpenAI and Tavily API keys.

---

## Run the Notebook

```bash
jupyter notebook demo.ipynb
```

Or open `demo.ipynb` in Jupyter Lab or VS Code.

---

## Run the Streamlit App

```bash
streamlit run app.py
```

---

## Project Structure

```
multi_agent_skills_app/
├── app.py              # Streamlit chat UI
├── agent.py            # Deep Agent with skills
├── tools.py            # Custom tools
├── demo.ipynb          # Demo notebook
├── skills/             # Skill definitions (SKILL.md)
└── requirements.txt
```
