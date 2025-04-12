from dataclasses import dataclass
import requests

from schema import UserGoogleLoginSchema
from settings import DBSettings


@dataclass
class GoogleClient:
    settings: DBSettings

    def _get_user_access_token(self, code: str) -> dict:
        data = {
            'code': code,
            'client_id': self.settings.GOOGLE_CLIENT_ID,
            'client_secret': self.settings.GOOGLE_SECRET_KEY,
            'redirect_uri': self.settings.GOOGLE_REDIRECT_URI,
            'grant_type': 'authorization_code'
        }
        response = requests.post(self.settings.GOOGLE_TOKEN_URL, data=data)
        return response.json()['access_token']

    def get_user_info(self, code: str) -> UserGoogleLoginSchema:
        access_token = self._get_user_access_token(code=code)
        user_info = (requests.get('https://www.googleapis.com/oauth2/v1/userinfo',
                                  headers={'Authorization': f"Bearer {access_token}"}))
        print(user_info)
        return UserGoogleLoginSchema(**user_info.json(), access_token=access_token)