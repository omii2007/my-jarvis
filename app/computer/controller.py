
import webbrowser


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
