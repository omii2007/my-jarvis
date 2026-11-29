class ApprovalManager:

    ACTION_PERMISSIONS = {
        "create_linkedin_draft": False,
        "edit_linkedin_draft": False,
        "save_draft": False,
        "open_linkedin": False,
        "research_topic": False,
        "publish_linkedin_post": True,
        "send_linkedin_message": True,
        "delete_file": True,
        "purchase_item": True,
        "schedule_post": True,
        "format_linkedin_post": False,
        "review_linkedin_draft": False,
        "format_linkedin_post": False,
    }

    def requires_approval(self, action):

        return self.ACTION_PERMISSIONS.get(action, True)

    def check_approval(self, action, approved=False):

        if action not in self.ACTION_PERMISSIONS:
            return False, "Unknown action. Execution blocked."

        if self.requires_approval(action) and not approved:
            return False, "User approval required."

        return True, "Action approved."