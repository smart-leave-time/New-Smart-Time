"""Print emails in the terminal of a local computer, readable and with links that can be copied."""

from django.core.mail.backends.console import EmailBackend as ConsoleBackend


class EmailBackend(ConsoleBackend):
    def write_message(self, message):
        # Django prints the encoded message, which breaks a long reset link over two lines.
        self.stream.write(f"To: {', '.join(message.to)}\nSubject: {message.subject}\n\n{message.body}\n{'-' * 79}\n")
