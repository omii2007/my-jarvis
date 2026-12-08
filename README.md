# J.A.R.V.I.S - Personal AI Desktop Assistant

JARVIS is a locally powered AI desktop assistant built with Python, PySide6, and Ollama.

It combines conversational AI, task planning, desktop application launching, LinkedIn content drafting, and live web research.

## Features

### 1. AI Assistant
- Local AI conversations using Ollama.
- Task understanding and planning.
- Tool-based task execution.
- Integration with the Qwen 2.5 3B language model.

### 2. Desktop Automation
- Launch supported Windows applications.
- Execute registered tools.
- Approval system for protected actions.
- Support for applications such as:
  - Notepad
  - Calculator
  - Google Chrome
  - Visual Studio Code
  - Spotify
  - Windows Clock
  - Paint
  - File Explorer

### 3. LinkedIn Assistant
- Generate LinkedIn post drafts.
- Improve existing drafts.
- Save drafts locally.
- Review generated content.
- Require user approval for publishing actions.

**Current limitation:** Actual LinkedIn publishing has not been implemented.

### 4. Live Web Research
- Search the internet using DuckDuckGo.
- Retrieve webpage content.
- Generate research reports using local AI.
- Display source links.
- Check claims against retrieved sources.
- Identify unsupported claims.

**Current limitation:** Claim verification currently uses heuristic text matching. It does not guarantee factual accuracy.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| PySide6 | Desktop graphical interface |
| Ollama | Local AI model runtime |
| Qwen 2.5 3B | Language model |
| DuckDuckGo Search | Web search provider |
| Requests | HTTP requests and webpage retrieval |
| psutil | System and process utilities |
| Git | Version control |

## Installation

### Prerequisites

Install the following before running JARVIS:

- Python
- Git
- Ollama
- Visual Studio Code (recommended)

### 1. Clone the repository

```bash
git clone https://github.com/omii2007/my-jarvis.git
cd my-jarvis
```

### 2. Create a virtual environment

```powershell
python -m venv venv
```

### 3. Activate the virtual environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install Python dependencies

```powershell
python -m pip install -r requirements.txt
```

### 5. Install and configure Ollama

Install Ollama separately.

Download the required model:

```powershell
ollama pull qwen2.5:3b
```

Make sure Ollama is running before launching JARVIS.

### 6. Launch JARVIS

From the project directory:

```powershell
python main.py
```

## Project Structure

```text
JARVIS/
│
├── app/
│   ├── agents/
│   │   ├── task_understanding.py
│   │   ├── task_planner.py
│   │   ├── task_executor.py
│   │   └── tool_registry.py
│   │
│   ├── computer/
│   │   └── controller.py
│   │
│   ├── core/
│   ├── database/
│   ├── linkedin/
│   │
│   ├── memory/
│   │
│   ├── security/
│   │   └── approval_manager.py
│   │
│   └── web_search/
│       ├── duckduckgo_search.py
│       ├── search_manager.py
│       ├── ai_summarizer.py
│       ├── webpage_reader.py
│       └── claim_verifier.py
│
├── drafts/
│
├── main.py
├── requirements.txt
│
├── test_agent.py
├── test_approval.py
├── test_computer.py
├── test_web_search.py
├── test_search_manager.py
├── test_ai_summarizer.py
├── test_webpage_reader.py
├── test_claim_verifier.py
└── test_verifier_accuracy.py
```

## Running Tests

Activate the virtual environment before running tests.

### Agent tests

```powershell
python test_agent.py
```

### Approval system tests

```powershell
python test_approval.py
```

### Computer control tests

```powershell
python test_computer.py
```

### Web search tests

```powershell
python test_web_search.py
```

### Search manager tests

```powershell
python test_search_manager.py
```

### AI summarizer tests

```powershell
python test_ai_summarizer.py
```

### Webpage reader tests

```powershell
python test_webpage_reader.py
```

### Claim verifier tests

```powershell
python test_claim_verifier.py
```

### Claim verifier accuracy tests

```powershell
python test_verifier_accuracy.py
```

### Compile the project

```powershell
python -m compileall app main.py
```

## Security and Approval

JARVIS uses an approval system to protect sensitive operations.

Examples:

- Creating LinkedIn drafts is allowed.
- Editing LinkedIn drafts is allowed.
- Publishing LinkedIn posts requires approval.
- Deleting files requires approval.
- Unknown actions are blocked.

The approval system is designed to prevent sensitive operations from executing without user authorization.

## Current Development Status

- [x] Agent engine
- [x] Task understanding
- [x] Task planning
- [x] Task execution
- [x] Desktop graphical interface
- [x] Approval system
- [x] Desktop application launching
- [x] LinkedIn draft generation
- [x] LinkedIn draft improvement
- [x] Live web search
- [x] Webpage extraction
- [x] AI research summarization
- [x] Claim verification
- [x] Research integration into desktop GUI
- [ ] Actual LinkedIn publishing
- [ ] Image-based LinkedIn post creation
- [ ] Advanced conversation memory
- [ ] Dynamic application discovery

## Future Improvements

Planned improvements include:

- Image-based LinkedIn post creation.
- Vision model integration.
- Improved research accuracy.
- Better source quality evaluation.
- Advanced conversation memory.
- More desktop automation capabilities.
- Additional search providers.

## Known Limitations

- LinkedIn publishing is not implemented.
- Claim verification uses heuristic text matching and is not a guarantee of truth.
- Web search results can vary in relevance and quality.
- Some webpages may block automated retrieval.
- Research quality depends on the available sources and local language model.
- Application launching currently uses a predefined list of supported applications.

## Developer

Created as a personal AI desktop assistant project.

**GitHub Repository:**
https://github.com/omii2007/my-jarvis