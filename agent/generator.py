from agent.config import Config

class PostGenerator:
    def __init__(self):
        self.client = None
        if Config.OPENAI_API_KEY:
            from openai import OpenAI
            self.client = OpenAI(api_key=Config.OPENAI_API_KEY)

    def generate_twitter_post(self, resource):
        hashtags = self._get_hashtags(resource)
        content = f"New AppSec Resource: {resource.name}\n\n"
        content += f"Type: {resource.resource_type}\n"
        content += f"Category: {resource.category}\n"
        content += f"Link: {resource.url}\n\n"
        content += " ".join(hashtags)
        
        # Twitter has 280 char limit
        if len(content) > 280:
            content = f"New Resource: {resource.name}\n{resource.url}\n\n" + " ".join(hashtags)
        
        return content

    def generate_linkedin_post(self, resource):
        hashtags = self._get_hashtags(resource)
        content = f"🚀 New Resource Added to Awesome AppSec!\n\n"
        content += f"Title: {resource.name}\n"
        content += f"Category: {resource.category} ({resource.resource_type})\n\n"
        content += f"Check it out here: {resource.url}\n\n"
        content += "Maintain your security knowledge with the latest resources. #AppSec #CyberSecurity #InfoSec "
        content += " ".join(hashtags)
        
        return content

    def _get_hashtags(self, resource):
        tags = ["#AppSec", "#InfoSec"]
        if resource.category:
            clean_cat = resource.category.split('-')[-1].replace(' ', '')
            tags.append(f"#{clean_cat}")
        return list(set(tags))

    def generate_with_ai(self, resource, platform):
        if not self.client:
            return self.generate_twitter_post(resource) if platform == 'twitter' else self.generate_linkedin_post(resource)
        
        prompt = f"Generate a catchy {platform} post for a new application security resource:\n"
        prompt += f"Name: {resource.name}\n"
        prompt += f"Category: {resource.category}\n"
        prompt += f"Type: {resource.resource_type}\n"
        prompt += f"URL: {resource.url}\n"
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}]
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"AI Generation failed: {e}")
            return self.generate_twitter_post(resource) if platform == 'twitter' else self.generate_linkedin_post(resource)
