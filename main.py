
import sys
import json
import html
import urllib.request
import urllib.error

from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QLineEdit,
)
from PySide6.QtCore import Qt, QThread, Signal

from app.agents.task_planner import TaskPlanner
from app.computer.controller import ComputerController
from app.linkedin.content_writer import LinkedInContentWriter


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


# -----------------------------------------
# MAIN JARVIS APPLICATION
# -----------------------------------------

class JarvisAI(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("JARVIS - Personal AI Assistant")
        self.setMinimumSize(850, 650)

        # Initialize JARVIS modules
        self.planner = TaskPlanner()
        self.computer = ComputerController()
        self.content_writer = LinkedInContentWriter()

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

        self.setup_ui()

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
    # SEND COMMAND
    # -------------------------------------

    def send_command(self):

        command = self.input.text().strip()

        if not command:
            return

        if self.worker is not None:
            return

        self.input.clear()

        safe_command = html.escape(command)

        self.chat.append(
            f"<br><b style='color:#55b8ff;'>YOU:</b> {safe_command}"
        )

        # Save previous conversation before adding this request
        previous_messages = self.messages[1:].copy()

        # Add current request to conversation history
        self.messages.append({
            "role": "user",
            "content": command
        })

        # ---------------------------------
        # LINKEDIN CONTENT GENERATION
        # ---------------------------------

        if self.content_writer.is_content_request(command):

            self.is_content_task = True

            self.chat.append(
                "<b style='color:#35df91;'>JARVIS:</b> "
                "Preparing your LinkedIn content..."
            )

            messages_for_ai = self.content_writer.build_messages(
                command,
                previous_messages
            )

            self.start_ai_worker(messages_for_ai)
            return

        # ---------------------------------
        # COMPUTER TASK PLANNER
        # ---------------------------------

        self.is_content_task = False

        steps = self.planner.plan(command)

        if steps:

            self.chat.append(
                "<br><b style='color:#ffcc55;'>JARVIS PLAN:</b>"
            )

            for number, step in enumerate(steps, start=1):
                self.chat.append(
                    f"{number}. {html.escape(step)}"
                )

            self.set_busy(True, "● EXECUTING TASK...")

            success, result = self.computer.open_linkedin()

            self.chat.append(
                "<br><b style='color:#35df91;'>JARVIS:</b> "
                + html.escape(result)
            )

            self.messages.append({
                "role": "assistant",
                "content": result
            })

            if success:
                self.set_busy(False, "● TASK COMPLETED")
            else:
                self.set_busy(False, "● TASK FAILED", error=True)

            return

        # ---------------------------------
        # NORMAL AI CHAT
        # ---------------------------------

        messages_for_ai = self.messages.copy()
        self.start_ai_worker(messages_for_ai)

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

        self.worker = None
        self.send_button.setEnabled(True)
        self.input.setEnabled(True)
        self.input.setFocus()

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
