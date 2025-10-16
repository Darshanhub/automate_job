"""Gemini Computer Use API wrapper."""
import base64
from typing import Optional
import google.generativeai as genai
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Configure Gemini
genai.configure(api_key=settings.GEMINI_API_KEY)


class GeminiComputerUse:
    """Wrapper for Gemini Computer Use capabilities."""
    
    def __init__(self):
        self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
    
    async def plan_actions(
        self,
        screenshot: bytes,
        goal: str,
        context: dict,
        previous_actions: Optional[list[dict]] = None,
    ) -> dict:
        """
        Get next actions from Gemini based on screenshot and goal.
        
        Args:
            screenshot: Screenshot bytes (PNG)
            goal: Goal to accomplish
            context: Additional context (URL, profile info, etc.)
            previous_actions: Previously executed actions
        
        Returns:
            Dict with 'actions' list and 'done' boolean
        """
        # Encode screenshot
        screenshot_b64 = base64.b64encode(screenshot).decode('utf-8')
        
        # Build prompt
        prompt = self._build_prompt(goal, context, previous_actions)
        
        try:
            # Call Gemini with image
            response = self.model.generate_content([
                prompt,
                {
                    "mime_type": "image/png",
                    "data": screenshot_b64
                }
            ])
            
            # Parse response into structured actions
            actions = self._parse_response(response.text)
            
            logger.info(
                "Gemini planned actions",
                actions_count=len(actions.get("actions", [])),
                done=actions.get("done", False),
            )
            
            return actions
        
        except Exception as e:
            logger.error("Failed to get Gemini response", error=str(e))
            return {"actions": [], "done": False, "error": str(e)}
    
    def _build_prompt(
        self,
        goal: str,
        context: dict,
        previous_actions: Optional[list[dict]] = None,
    ) -> str:
        """Build prompt for Gemini."""
        
        prompt = f"""You are an AI assistant helping to fill out a job application form.

GOAL: {goal}

CURRENT URL: {context.get('url', 'unknown')}

PROFILE INFORMATION (use only this truthful data):
{context.get('profile', {})}

INSTRUCTIONS:
1. Analyze the current screenshot
2. Identify the next 1-3 actions needed to progress toward the goal
3. Return actions in JSON format
4. Use ONLY information from the profile - never fabricate data
5. For checkboxes: decline marketing consent, accept required TOU/privacy
6. If you see a confirmation message or "Application submitted", return done=true

AVAILABLE ACTIONS:
- click: {{selector: "css selector", description: "what to click"}}
- type: {{selector: "css selector", text: "text to type", description: "field name"}}
- select: {{selector: "css selector", value: "option value", description: "dropdown name"}}
- upload: {{selector: "css selector", file: "resume.pdf" or "cover_letter.txt"}}
- wait_for: {{selector: "css selector", timeout: 5000}}
- done: {{}}

"""
        
        if previous_actions:
            prompt += f"\nPREVIOUS ACTIONS:\n"
            for action in previous_actions[-5:]:  # Last 5 actions
                prompt += f"- {action.get('type')}: {action.get('description', '')}\n"
        
        prompt += """
RETURN FORMAT (JSON):
{
  "actions": [
    {"type": "click", "selector": "#apply-button", "description": "Click apply button"},
    {"type": "type", "selector": "#email", "text": "user@example.com", "description": "Enter email"}
  ],
  "done": false,
  "reasoning": "Brief explanation of next steps"
}

If application is complete, return:
{
  "actions": [],
  "done": true,
  "reasoning": "Application submitted successfully"
}
"""
        
        return prompt
    
    def _parse_response(self, response_text: str) -> dict:
        """Parse Gemini response into structured actions."""
        import json
        import re
        
        # Try to extract JSON from response
        # Look for JSON code block
        json_match = re.search(r'```json\s*(\{.*?\})\s*```', response_text, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
        else:
            # Try to find raw JSON
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
            else:
                logger.warning("Could not extract JSON from response", response=response_text)
                return {"actions": [], "done": False, "error": "Failed to parse response"}
        
        try:
            parsed = json.loads(json_str)
            return parsed
        except json.JSONDecodeError as e:
            logger.error("Failed to parse JSON", error=str(e), json_str=json_str)
            return {"actions": [], "done": False, "error": "Invalid JSON"}
