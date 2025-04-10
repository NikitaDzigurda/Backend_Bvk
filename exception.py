class UserNotFoundedException(Exception):
    def __init__(self):
        self.detail = 'User not found'


class UserNotCorrectPasswordException(Exception):
    def __init__(self):
        self.detail = 'User not correct password'


class TokenNotCorrectException(Exception):
    detail = 'Invalid token or expired token'

