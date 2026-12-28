class ConsoleSMSBackend:

    def send(self, phone_number: str, message: str) -> None:
        """Print an SMS message to the development terminal."""

        print()
        print("=" * 60)
        print("WEBYSSEUS DEVELOPMENT SMS")
        print(f"To: {phone_number}")
        print(f"Message: {message}")
        print("=" * 60)
        print()