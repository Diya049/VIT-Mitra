
# VIT-Mitra
A voice-enabled AI assistant for answering campus queries at VIT built with *Rasa Open Source* to help students and visitors get quick answers about the college — courses, departments, offices, admissions, and more.

---

#  Introduction

This chatbot answers common questions about the college such as:

* Library information
* Available courses and programs
* Office locations and contacts
* School or department details
* Admission requirements for UG, PG, PhD, etc.

The bot uses **Rasa (NLU)** to understand user queries and **stories/rules** to determine the correct response.

---

#  Installation

## Prerequisites

* Python **3.8 or 3.9**
* pip
* git

> ⚠️ Some versions of Rasa do not fully support Python 3.10+. Python 3.8 or 3.9 is recommended.

---

## 1. Clone the repository

```bash
git clone https://github.com/Diya049/VIT-Mitra.git
cd VIT-Mitra
```

---

## 2. Create and activate a virtual environment

```bash
python -m venv venv
source venv/bin/activate
```

Windows:

```bash
venv\Scripts\activate
```

---

## 3. Upgrade pip

```bash
pip install --upgrade pip
```

---

## 4. Install dependencies

```bash
pip install -r requirements.txt
```

---

# Usage

## Train the model

Before running the chatbot, train the model:

```bash
rasa train
```

This creates a trained model inside the `models/` folder.

---

# Chatbot Modes

This chatbot supports **two interaction modes**:

1. **Text Mode** – chat with the bot directly in the terminal
2. **Voice Mode** – speak to the bot using your microphone and receive spoken responses

Each mode requires a different way to start the chatbot.

---

# 💬 Mode 1: Text Chat (Terminal)

### Step 1 – Activate the virtual environment

```bash
source venv/bin/activate
```

### Step 2 – Start the chatbot

```bash
rasa shell
```

You can now type messages directly in the terminal.

Example:

```
You: Where is the library?
Bot: The library is located near the academic block.
```

---

# 🎙️ Mode 2: Voice Chat

Voice mode allows you to **speak to the chatbot** and hear spoken responses.

---

## Running the Voice Chatbot

You need **three terminals running at the same time**.

Think of each terminal as a worker performing a different task.

---

### Terminal 1 — Action Server

Handles custom actions and dynamic responses.

```bash
source venv/bin/activate
rasa run actions
```

Wait until you see:

```
Action endpoint is up and running on http://0.0.0.0:5055
```

---

### Terminal 2 — Rasa Server

Runs the main chatbot engine and exposes the API used by the voice application.

```bash
source venv/bin/activate
rasa run --enable-api --cors "*"
```

Wait until you see:

```
Rasa server is up and running
```

---

### Terminal 3 — Voice Chat Interface

Start the voice application:

```bash
source venv/bin/activate
python voice_chat.py
```

Make sure:

* Your **microphone is connected**
* Microphone permissions are granted
* Your system audio is working

Now speak your question and the bot will respond with voice.

---

⚠️ Important:

Always start the terminals in this order:

1. Action Server
2. Rasa Server
3. Voice Chat Application

Stopping the first or second terminal will stop the chatbot from working.

---

# Useful Rasa Commands

```bash
rasa data validate      # Validate training data
rasa visualize          # Visualize conversation stories
rasa shell nlu          # Test intent recognition
rasa interactive        # Improve the bot interactively
rasa telemetry disable  # Disable telemetry
rasa --version          # Check installed version
```

---


# Project Structure

```
college-chatbot/
│
├── actions/
│   └── actions.py
│
├── data/
│   ├── nlu.yml
│   ├── stories.yml
│   └── rules.yml
│
├── domain.yml
├── config.yml
├── credentials.yml
├── endpoints.yml
├── voice_chat.py
├── requirements.txt
└── README.md
```

---
#  Improvements and Optimizations

To improve chatbot performance:

* Add more examples in `data/nlu.yml`
* Improve conversation flows in `stories.yml`
* Add fallback handling for unknown queries
* Increase training epochs in `config.yml`
* Add entity extraction for structured information
* Regularly test the chatbot using `rasa test`

---

# Technologies Used

* Python
* Rasa Open Source
* Natural Language Processing
* Speech Recognition
* Text-to-Speech


