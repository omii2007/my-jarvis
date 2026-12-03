
import webbrowser
import subprocess
import shutil
from pathlib import Path


class ComputerController:

    def open_linkedin(self):

        try:
            opened = webbrowser.open_new_tab(
                "https://www.linkedin.com/"
            )

            if opened:
                return True, "LinkedIn opened in your default browser."

            return False, "Could not open LinkedIn."

        except Exception as error:
            return False, str(error)
        
    def open_application(self, application):

        applications = {
            "notepad": "notepad.exe",
            "calculator": "calc.exe",
            "calc": "calc.exe",

            "chrome": "chrome.exe",
            "google chrome": "chrome.exe",

            "vscode": "code.exe",
            "vs code": "code.exe",
            "visual studio code": "code.exe",
            "code editor": "code.exe"
        }

        application = application.lower().strip()

        if application not in applications:
            return False, f"Application not supported: {application}"

        executable = applications[application]

        try:
            executable_path = shutil.which(executable)

            if application == "chrome":
                chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

                if Path(chrome_path).exists():
                    executable_path = chrome_path
                    
            if application == "vscode":
                vscode_path = str(
                    Path.home() /
                    "AppData/Local/Programs/Microsoft VS Code/Code.exe"
                )

                if Path(vscode_path).exists():
                    executable_path = vscode_path
            if executable_path:
                subprocess.Popen([executable_path])
                return True, f"Opening {application}."

            if application in ["notepad", "calculator"]:
                subprocess.Popen([executable])
                return True, f"Opening {application}."

            return False, f"{application} was not found on this computer."

        except Exception as error:
            return False, str(error)
