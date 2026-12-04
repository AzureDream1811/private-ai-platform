from backend.app.core.exceptions import ConflictException


class EmailAlreadyExistsException(ConflictException):
    def __init__(self):
        super().__init__("Email already exists")

class InvalidCredentialsException(ConflictException):
    def __init__(self):
        super().__init__("Invalid email or password")