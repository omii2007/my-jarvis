
import sys
import json
import html
import threading
import urllib.request
import urllib.error


from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QPushButton, QTextEdit, QLineEdit,
    QMessageBox
)


from PySide6.QtCore import Qt, QThread, Signal

from app.computer.controller import ComputerController
from app.linkedin.content_writer import LinkedInContentWriter
from app.agents.task_understanding import TaskUnderstanding
from app.agents.task_planner import TaskPlanner
from app.agents.tool_registry import ToolRegistry
from app.agents.task_executor import TaskExecutor
from app.security.approval_manager import ApprovalManager
from app.web_search.search_manager import SearchManager
from app.web_search.ai_summarizer import AIResearchSummarizer
from app.web_search.claim_verifier import ClaimVerifier


# -----------------------------------------
# OLLAMA AI WORKER
# -----------------------------------------

class ChatWorker(QThread):
    response_ready = Signal(str)
    error_occurred = Signal(str)

    def __init__(self, messages):
        super().__init__()
        self.messages = messages

    def run(self):
        try:
            data = {
                "model": "qwen2.5:3b",
                "messages": self.messages,
                "stream": False
            }

            request = urllib.request.Request(
                "http://localhost:11434/api/chat",
                data=json.dumps(data).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST"
            )

            with urllib.request.urlopen(request, timeout=300) as response:
                result = json.loads(response.read().decode("utf-8"))

            answer = result["message"]["content"]
            self.response_ready.emit(answer)

        except urllib.error.URLError as error:
            self.error_occurred.emit(
                "Could not connect to Ollama. Make sure Ollama is running.\n"
                + str(error)
            )

        except Exception as error:
            self.error_occurred.emit(str(error))


class TaskWorker(QThread):

    plan_ready = Signal(object)
    result_ready = Signal(list)
    error_occurred = Signal(str)
    cancelled = Signal()

    def __init__(
        self,
        understanding,
        planner,
        executor,
        command
    ):
        super().__init__()

        self.understanding = understanding
        self.planner = planner
        self.executor = executor
        self.command = command

        self.approved_actions = set()
        self.approval_event = threading.Event()
        self.shutdown_event = threading.Event()

    def run(self):
        try:
            # Understand the command in the background
            understanding = self.understanding.understand(
                self.command
            )

            if understanding["intent"] == "chat":
                self.plan_ready.emit({
                    "intent": "chat",
                    "plan": []
                })
                return

            # Create the plan in the background
            plan = self.planner.plan(
                understanding,
                user_command=self.command
            )

            self.plan_ready.emit({
                "intent": "task",
                "plan": plan
            })

            if not plan:
                return

            # Identify actions requiring approval
            protected_actions = [
                step["action"]
                for step in plan
                if self.executor.approval_manager.requires_approval(
                    step["action"]
                )
            ]

            # Wait for the GUI to receive approval
            if protected_actions:

                while not self.approval_event.wait(timeout=0.2):

                    if self.shutdown_event.is_set():
                        return

                if self.shutdown_event.is_set():
                    return


                if not set(protected_actions).issubset(
                    self.approved_actions
                ):
                    self.cancelled.emit()
                    return

            # Execute the task in the background
            results = self.executor.execute(
                plan,
                approved_actions=self.approved_actions,
                user_command=self.command
            )

            self.result_ready.emit(results)

        except Exception as error:
            self.error_occurred.emit(str(error))

    def stop(self):
        self.shutdown_event.set()
        self.approval_event.set()

# -----------------------------------------
# MAIN JARVIS APPLICATION
# -----------------------------------------

class JarvisAI(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("JARVIS - Personal AI Assistant")
        self.setMinimumSize(850, 650)

        # Initialize JARVIS modules
        self.understanding = TaskUnderstanding()
        self.planner = TaskPlanner()
        self.registry = ToolRegistry()
        self.approval_manager = ApprovalManager()

        self.executor = TaskExecutor(
            self.registry,
            self.approval_manager
        )

        self.computer = ComputerController()
        self.content_writer = LinkedInContentWriter()
        
        self.search_manager = SearchManager()
        self.research_summarizer = AIResearchSummarizer()
        self.claim_verifier = ClaimVerifier()

        self.worker = None
        self.is_content_task = False

        # Conversation memory
        self.messages = [
            {
                "role": "system",
                "content": (
                    "You are JARVIS, a helpful personal AI assistant. "
                    "Be clear, useful, accurate, and practical. "
                    "Never claim to have performed an action that you "
                    "have not actually performed."
                )
            }
        ]

        # Register available tools
        self.registry.register(
            "create_linkedin_draft",
            self.create_linkedin_draft,
            "Create a LinkedIn draft"
        )

        self.registry.register(
            "edit_linkedin_draft",
            self.edit_linkedin_draft,
            "Improve the latest LinkedIn draft"
        )

        self.registry.register(
            "research_topic",
            self.research_topic,
            "Research and explain a topic"
        )

        self.registry.register(
            "review_linkedin_draft",
            self.review_linkedin_draft,
            "Review the latest LinkedIn draft"
        )

        self.registry.register(
            "open_application",
            self.open_application,
            "Open a Windows application"
        )

        self.setup_ui()

    def open_application(self, command):
        command_lower = command.lower()

        applications = {
            "notepad": "notepad",
            "calculator": "calculator",
            "chrome": "chrome",
            "vscode": "vscode",
            "vs code": "vscode",
            "code editor": "vscode",
            "visual studio code": "vscode",
            "spotify": "spotify",
            "clock": "clock",
            "paint": "paint",
            "file explorer": "file explorer"
        }

        for name, application_id in applications.items():
            if name in command_lower:
                success, message = self.computer.open_application(
                    application_id
                )

                if not success:
                    raise RuntimeError(message)

                return message

        raise ValueError("I couldn't identify the application to open.")


        
    
    # -------------------------------------
    # USER INTERFACE
    # -------------------------------------

    def setup_ui(self):

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(12)

        central_widget.setLayout(main_layout)

        # Heading
        title = QLabel("J.A.R.V.I.S")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("""
            font-size: 32px;
            font-weight: bold;
            color: #35df91;
            padding: 10px;
        """)

        subtitle = QLabel("YOUR PERSONAL AI ASSISTANT")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("""
            font-size: 11px;
            color: #aaaaaa;
            letter-spacing: 3px;
            padding-bottom: 10px;
        """)

        # Chat area
        self.chat = QTextEdit()
        self.chat.setReadOnly(True)
        self.chat.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextBrowserInteraction
        )
        self.chat.setPlaceholderText("Your conversation with JARVIS will appear here...")
        self.chat.setStyleSheet("""
            QTextEdit {
                background-color: #111820;
                color: #eeeeee;
                border: 1px solid #263746;
                border-radius: 10px;
                padding: 12px;
                font-size: 14px;
            }
        """)

        # Status
        self.status = QLabel("● AI BRAIN READY")
        self.status.setStyleSheet("""
            color: #35df91;
            font-size: 12px;
            font-weight: bold;
        """)

        # Input
        self.input = QLineEdit()
        self.input.setPlaceholderText("Tell JARVIS what you want...")
        self.input.setStyleSheet("""
            QLineEdit {
                background-color: #18232e;
                color: white;
                border: 1px solid #34495e;
                border-radius: 8px;
                padding: 12px;
                font-size: 14px;
            }
        """)

        # Send button
        self.send_button = QPushButton("SEND")
        self.send_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.send_button.setStyleSheet("""
            QPushButton {
                background-color: #16885b;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 12px 25px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #20a873;
            }

            QPushButton:disabled {
                background-color: #555555;
            }
        """)

        # IMPORTANT: connect the button to the method
        self.send_button.clicked.connect(self.send_command)
        self.input.returnPressed.connect(self.send_command)

        input_layout = QHBoxLayout()
        input_layout.addWidget(self.input)
        input_layout.addWidget(self.send_button)

        # Add everything to the window
        main_layout.addWidget(title)
        main_layout.addWidget(subtitle)
        main_layout.addWidget(self.chat)
        main_layout.addWidget(self.status)
        main_layout.addLayout(input_layout)

        self.setStyleSheet("QMainWindow { background-color: #0b1118; }")

        self.chat.append(
            "<b style='color:#35df91;'>JARVIS:</b> "
            "Systems online. How can I help you?"
        )


    # -------------------------------------
    # LINKEDIN TOOL METHODS
    # -------------------------------------

    def call_local_ai(self, messages):

        data = {
            "model": "qwen2.5:3b",
            "messages": messages,
            "stream": False
        }

        request = urllib.request.Request(
            "http://localhost:11434/api/chat",
            data=json.dumps(data).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urllib.request.urlopen(request, timeout=300) as response:
            result = json.loads(response.read().decode("utf-8"))

        return result["message"]["content"]


    def get_latest_draft(self):

        drafts_folder = Path(__file__).parent / "drafts"

        if not drafts_folder.exists():
            raise FileNotFoundError("Drafts folder does not exist.")

        draft_files = sorted(
            [
                file for file in drafts_folder.glob("linkedin_*.txt")
                if not file.name.startswith("linkedin_improved_")
            ],
            key=lambda file: file.stat().st_mtime,
            reverse=True
        )

        for draft_file in draft_files:

            content = draft_file.read_text(encoding="utf-8")

            if not content.strip():
                continue

            if "POST:" not in content.upper():
                continue

            if "please provide your latest linkedin draft" in content.lower():
                continue

            return draft_file, content

        raise FileNotFoundError("No valid LinkedIn draft found.")


    def create_linkedin_draft(self, command):

        messages = self.content_writer.build_messages(command)

        content = self.call_local_ai(messages)

        if not content.strip() or "POST:" not in content.upper():
            raise RuntimeError("Invalid LinkedIn draft generated.")

        drafts_folder = Path(__file__).parent / "drafts"
        drafts_folder.mkdir(parents=True, exist_ok=True)

        filename = (
            "linkedin_"
            + datetime.now().strftime("%Y%m%d_%H%M%S")
            + ".txt"
        )

        draft_path = drafts_folder / filename
        draft_path.write_text(content, encoding="utf-8")

        return f"LinkedIn draft saved: {draft_path}"


    def edit_linkedin_draft(self, command):

        draft_file, original_content = self.get_latest_draft()

        messages = self.content_writer.improve_post(original_content)

        improved_content = self.call_local_ai(messages)

        if not improved_content.strip():
            raise RuntimeError("Improved draft is empty.")

        filename = (
            "linkedin_improved_"
            + datetime.now().strftime("%Y%m%d_%H%M%S")
            + ".txt"
        )

        improved_path = draft_file.parent / filename

        improved_path.write_text(
            improved_content,
            encoding="utf-8"
        )

        return f"Improved draft saved: {improved_path}"


    def review_linkedin_draft(self, command):

        draft_file, original_content = self.get_latest_draft()

        messages = self.content_writer.review_post(original_content)

        review = self.call_local_ai(messages)

        if not review.strip():
            raise RuntimeError("Review result is empty.")

        return (
            f"Review completed for {draft_file.name}:\n\n"
            + review
        )

    def research_topic(self, command):

        if not command or not command.strip():
            raise ValueError("Please provide a research topic.")

        # Step 1: Search the internet and read webpages.
        results = self.search_manager.search(
            command,
            max_results=10,
            max_pages=10
        )

        # Keep only sources with readable content.
        usable_sources = [
            result for result in results
            if result.get("content", "").strip()
        ]

        if len(usable_sources) < 2:
            raise RuntimeError(
                f"Only {len(usable_sources)} readable sources found. "
                "At least 2 sources are required."
            )

        # Step 2: Generate a research report using local Qwen.
        summary = self.research_summarizer.summarize(
            command,
            usable_sources
        )

        if not summary or not summary.strip():
            raise RuntimeError("Research report generation failed.")

        # Step 3: Verify factual claims against retrieved sources.
        verification = self.claim_verifier.verify(
            summary,
            usable_sources
        )

        report = verification.get("report", "")

        if not report.strip():
            raise RuntimeError("No verified research content was produced.")

        # Step 4: Prepare source information for the GUI.
        sources = []

        for index, source in enumerate(usable_sources, start=1):

            sources.append({
                "number": index,
                "title": source.get("title", "Untitled source"),
                "url": source.get("url", "")
            })

        return {
            "type": "research",
            "report": report,
            "sources": sources,
            "verified_count": verification.get("verified_count", 0),
            "rejected_count": verification.get("rejected_count", 0)
        }
    
    
    # -------------------------------------
    # SEND COMMAND
    # -------------------------------------


    def send_command(self):

        command = self.input.text().strip()

        if not command or self.worker is not None:
            return

        self.input.clear()

        self.current_command = command

        self.chat.append(
            f"<br><b style='color:#55b8ff;'>YOU:</b> "
            + html.escape(command)
        )

        self.set_busy(True, "● JARVIS IS THINKING...")

        worker = TaskWorker(
            self.understanding,
            self.planner,
            self.executor,
            command
        )

        self.worker = worker

        worker.plan_ready.connect(self.on_task_plan)
        worker.result_ready.connect(self.on_task_result)
        worker.error_occurred.connect(self.on_task_error)
        worker.cancelled.connect(self.on_task_cancelled)
        worker.finished.connect(self.on_worker_finished)

        worker.start()

    def on_task_plan(self, payload):

        # Ordinary conversation: send it to Ollama
        if payload["intent"] == "chat":

            self.messages.append({
                "role": "user",
                "content": self.current_command
            })

            self.start_ai_worker(self.messages.copy())
            return

        plan = payload.get("plan", [])

        if not plan:
            self.chat.append(
                "<br><b style='color:#ff6464;'>JARVIS:</b> "
                "I couldn't identify an action for that request."
            )

            self.set_busy(False, "● AI BRAIN CONNECTED")
            return

        self.chat.append(
            "<br><b style='color:#ffcc55;'>JARVIS PLAN:</b>"
        )

        for step in plan:
            self.chat.append(
                f"<br>{step['step']}. "
                + html.escape(step["description"])
            )

        protected_actions = [
            step["action"]
            for step in plan
            if self.approval_manager.requires_approval(
                step["action"]
            )
        ]

        # Ask for approval in the GUI thread
        if protected_actions:

            action_names = ", ".join(protected_actions)

            reply = QMessageBox.question(
                self,
                "JARVIS - Approval Required",
                f"JARVIS wants permission to perform:\n\n"
                f"{action_names}\n\n"
                "Do you approve?",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )

            worker = self.worker

            if worker is None or not worker.isRunning():
                self.chat.append(
                    "<br><b style='color:#ff6464;'>JARVIS:</b> "
                    "Task worker is no longer available."
                )
                self.set_busy(False, "● TASK STOPPED")
                return

            if reply == QMessageBox.StandardButton.Yes:
                worker.approved_actions = set(protected_actions)

            worker.approval_event.set()
        else:
            self.set_busy(True, "● EXECUTING TASK...")


    def on_task_result(self, results):

        if not results:
            self.chat.append(
                "<br><b style='color:#ff6464;'>JARVIS:</b> "
                "I couldn't identify an executable task."
            )
            self.set_busy(False, "● TASK COMPLETED")
            return

        for result in results:

            if result["status"] != "completed":
                self.chat.append(
                    "<br><b style='color:#ff6464;'>JARVIS:</b> "
                    + html.escape(result["message"])
                )
                continue

            message = result["message"]

            # Display structured research results.
            if isinstance(message, dict) and message.get("type") == "research":

                report = message.get("report", "")

                safe_report = html.escape(report).replace("\n", "<br>")

                self.chat.append(
                    "<br><b style='color:#35df91;'>JARVIS RESEARCH:</b><br>"
                    + safe_report
                )

                self.chat.append(
                    "<br><b style='color:#ffcc55;'>SOURCES:</b>"
                )

                for source in message.get("sources", []):

                    title = html.escape(source.get("title", "Untitled source"))
                    url = source.get("url", "")

                    if url.startswith(("https://", "http://")):

                        safe_url = html.escape(url, quote=True)

                        self.chat.append(
                            f"<br>[{source.get('number', '')}] "
                            f"<a href='{safe_url}'>{title}</a>"
                        )

                    else:
                        self.chat.append(f"<br>{title}")

                self.chat.append(
                    "<br><br><b>Verification:</b> "
                    f"{message.get('verified_count', 0)} supported, "
                    f"{message.get('rejected_count', 0)} rejected."
                )

            else:
                safe_result = html.escape(str(message))

                self.chat.append(
                    "<br><b style='color:#35df91;'>JARVIS:</b> "
                    + safe_result.replace("\n", "<br>")
                )

        self.set_busy(False, "● TASK COMPLETED")


    def on_task_error(self, error):
        self.chat.append(
            "<br><b style='color:#ff6464;'>JARVIS ERROR:</b> "
            + html.escape(error)
        )
        self.set_busy(False, "● TASK FAILED", error=True)

    def on_task_cancelled(self):

        self.chat.append(
            "<br><b style='color:#ff6464;'>JARVIS:</b> "
            "Action cancelled. Nothing was executed."
        )

        self.set_busy(False, "● ACTION CANCELLED")


    # -------------------------------------
    # START AI WORKER
    # -------------------------------------

    def start_ai_worker(self, messages):

        self.set_busy(True, "● JARVIS IS THINKING...")

        self.worker = ChatWorker(messages)

        self.worker.response_ready.connect(self.on_response)
        self.worker.error_occurred.connect(self.on_error)
        self.worker.finished.connect(self.on_worker_finished)

        self.worker.start()

        # -------------------------------------
        # AI RESPONSE
        # -------------------------------------

    def on_response(self, answer):

        self.messages.append({
            "role": "assistant",
            "content": answer
        })

        safe_answer = html.escape(answer).replace("\n", "<br>")

        self.chat.append(
            "<br><b style='color:#35df91;'>JARVIS:</b> "
            + safe_answer
        )

        # Save LinkedIn content as a local draft
        if self.is_content_task:

            try:
                drafts_folder = Path(__file__).parent / "drafts"
                drafts_folder.mkdir(parents=True, exist_ok=True)

                filename = (
                    "linkedin_"
                    + datetime.now().strftime("%Y%m%d_%H%M%S")
                    + ".txt"
                )

                draft_path = drafts_folder / filename

                draft_path.write_text(
                    answer,
                    encoding="utf-8"
                )

                self.chat.append(
                    "<br><b style='color:#35df91;'>JARVIS:</b> "
                    "Draft saved successfully: "
                    + html.escape(filename)
                )

            except OSError as error:
                self.chat.append(
                    "<br><b style='color:#ff6464;'>JARVIS:</b> "
                    "Could not save draft: "
                    + html.escape(str(error))
                )

        self.is_content_task = False
        self.set_busy(False, "● AI BRAIN CONNECTED")

        # -------------------------------------
        # ERROR HANDLING
        # -------------------------------------

    def on_error(self, error):

        self.is_content_task = False

        self.chat.append(
            "<br><b style='color:#ff6464;'>JARVIS ERROR:</b> "
            + html.escape(error)
        )

        self.set_busy(False, "● CONNECTION ERROR", error=True)

    # -------------------------------------
    # WORKER FINISHED
    # -------------------------------------

    def on_worker_finished(self):

        finished_worker = self.sender()

        if self.worker is finished_worker:
            self.worker = None

        if self.worker is None:
            self.send_button.setEnabled(True)
            self.input.setEnabled(True)
            self.input.setFocus()

    def closeEvent(self, event):

        if self.worker is not None and self.worker.isRunning():

            if isinstance(self.worker, TaskWorker):
                self.worker.stop()

            self.worker.quit()

            if not self.worker.wait(5000):
                event.ignore()
                return

        event.accept()

    # -------------------------------------
    # UPDATE STATUS AND CONTROLS
    # -------------------------------------

    def set_busy(self, busy, message, error=False):

        self.status.setText(message)

        if error:
            color = "#ff6464"
        elif busy:
            color = "#ffcc55"
        else:
            color = "#35df91"

        self.status.setStyleSheet(
            f"color: {color}; font-size: 12px; font-weight: bold;"
        )

        self.send_button.setEnabled(not busy)
        self.input.setEnabled(not busy)

        if not busy:
            self.input.setFocus()


# -----------------------------------------
# START APPLICATION
# -----------------------------------------

if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = JarvisAI()
    window.show()

    sys.exit(app.exec())
