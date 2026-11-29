from app.security.approval_manager import ApprovalManager

manager = ApprovalManager()

actions = [
    "create_linkedin_draft",
    "edit_linkedin_draft",
    "publish_linkedin_post",
    "delete_file",
    "open_linkedin",
    "unknown_action"
]

for action in actions:

    approved, message = manager.check_approval(action)

    print("\nAction:", action)
    print("Allowed:", approved)
    print("Result:", message)