import httpx
from src.core.config import settings

class ProfileFetcher:
    def __init__(self, token: str):
        self.token = token
        self.headers = {"Authorization": f"Bearer {token}"}
    
    async def get_profile(self) -> dict:
        """Fetch the freelancer profile data from the backend API."""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{settings.BACKEND_API_URL}/profile/profile",
                    headers=self.headers
                )
                response.raise_for_status()
                return response.json()
            except httpx.HTTPError as e:
                # Log error and return empty or partial profile
                print(f"Error fetching profile: {e}")
                return {}

    async def get_portfolio(self) -> dict:
        """Fetch the freelancer portfolio data from the backend API."""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{settings.BACKEND_API_URL}/profile/portfolio",
                    headers=self.headers
                )
                response.raise_for_status()
                return response.json()
            except httpx.HTTPError as e:
                print(f"Error fetching portfolio: {e}")
                return {"portfolio": []}
