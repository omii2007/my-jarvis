from app.computer.controller import ComputerController

computer = ComputerController()

success, message = computer.open_application("vscode")








print("Success:", success)
print("Message:", message)