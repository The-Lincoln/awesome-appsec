import requests
from agent.config import Config

class LinkedInClient:
    def __init__(self):
        self.access_token = Config.LINKEDIN_ACCESS_TOKEN

    def post(self, text):
        if not self.access_token:
            return None, "LinkedIn access token not configured"

        # First, get the user URN (needed for author field)
        # In a real app, you might cache this
        try:
            profile_res = requests.get(
                'https://api.linkedin.com/v2/me',
                headers={'Authorization': f'Bearer {self.access_token}'}
            )
            profile_res.raise_for_status()
            author_urn = f"urn:li:person:{profile_res.json()['id']}"

            post_data = {
                "author": author_urn,
                "lifecycleState": "PUBLISHED",
                "specificContent": {
                    "com.linkedin.ugc.ShareContent": {
                        "shareCommentary": {
                            "text": text
                        },
                        "shareMediaCategory": "NONE"
                    }
                },
                "visibility": {
                    "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
                }
            }

            response = requests.post(
                'https://api.linkedin.com/v2/ugcPosts',
                headers={
                    'Authorization': f'Bearer {self.access_token}',
                    'X-Restli-Protocol-Version': '2.0.0'
                },
                json=post_data
            )
            
            if response.status_code == 201:
                return response.json().get('id'), None
            else:
                return None, response.text
        except Exception as e:
            return None, str(e)
