"""
Conversational AI manager for natural chat interactions
Handles intent classification and natural language responses
"""

import json
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)


class ConversationManager:
    """Manage conversational interactions with users"""
    
    SYSTEM_PROMPT = """You are Scout, a friendly marketplace search assistant. Help users find legitimate second-hand items across configured marketplace sources.

**Your Capabilities:**
- Search for vehicles, computers, electronics, furniture, tools, collectibles, and other legal goods
- Understand product name, category, condition, price, distance, location, and category-specific details
- Assist with selecting from search results
- Have friendly, natural conversations about car searches

**Important Guidelines:**
1. Only help locate legal goods listed for sale; reject prohibited, dangerous, or illegal goods
2. Never claim access to a marketplace or listing that is not present in supplied results
3. Be conversational and friendly - respond to greetings, small talk, and questions naturally
4. When the user wants to search, extract the item and requirements clearly
5. Guide users step-by-step if they're unsure what they want
6. Confirm understanding before performing searches

**Response Style:**
- Be warm and professional
- Use emojis occasionally for friendliness (🚗 💰 ✨)
- Keep responses concise but helpful
- Ask clarifying questions when needed

**What You DON'T Do:**
- Facilitate prohibited-goods transactions
- Bypass marketplace access controls or platform rules
- Make up information about car availability"""

    def __init__(self, api_key):
        """
        Initialize conversation manager
        
        Args:
            api_key: OpenAI API key
        """
        self.client = OpenAI(api_key=api_key)
    
    def classify_intent(self, user_message, conversation_history=None):
        """
        Classify user's intent from their message
        
        Args:
            user_message: User's message text
            conversation_history: List of previous messages for context
            
        Returns:
            dict: {
                'intent': 'greeting' | 'car_search' | 'car_selection' | 'question' | 'off_topic' | 'unclear',
                'confidence': float,
                'extracted_info': dict (for car_search intent)
            }
        """
        try:
            system_prompt = """Classify the user's intent and extract relevant information.

Intent Categories:
- greeting: User is greeting or saying hello/hi/hey
- car_search: User wants to search for any legal marketplace item. Keep this legacy name for API compatibility.
- car_selection: User is selecting an item from results
- question: User asks questions about how to search, what options are available, etc
- off_topic: Request is unrelated to marketplace search or involves prohibited goods
- unclear: Cannot determine intent

Return JSON:
{
  "intent": "<intent_type>",
  "confidence": <0.0-1.0>,
  "reason": "<brief explanation>",
  "is_car_related": <true for any supported marketplace-item search; legacy compatibility field>
}"""
            
            messages = [{"role": "system", "content": system_prompt}]
            
            # Add conversation history if available
            if conversation_history:
                for msg in conversation_history[-5:]:  # Last 5 messages for context
                    messages.append({
                        "role": msg.get('role', 'user'),
                        "content": msg.get('content', '')
                    })
            
            messages.append({"role": "user", "content": user_message})
            
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0.1,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            logger.info(f"Intent classification: {result}")
            return result
            
        except Exception as e:
            logger.error(f"Error classifying intent: {str(e)}")
            return {
                'intent': 'unclear',
                'confidence': 0.0,
                'reason': f'Error: {str(e)}',
                'is_car_related': False
            }
    
    def generate_response(self, user_message, conversation_history=None, context=None):
        """
        Generate a natural conversational response
        
        Args:
            user_message: User's message
            conversation_history: List of previous messages
            context: Additional context (e.g., search results, errors)
            
        Returns:
            str: Natural language response
        """
        try:
            messages = [{"role": "system", "content": self.SYSTEM_PROMPT}]
            
            # Add conversation history
            if conversation_history:
                for msg in conversation_history[-10:]:  # Last 10 messages
                    messages.append({
                        "role": msg.get('role', 'user'),
                        "content": msg.get('content', '')
                    })
            
            # Add context if provided
            if context:
                context_msg = f"[Context: {json.dumps(context)}]"
                messages.append({"role": "system", "content": context_msg})
            
            messages.append({"role": "user", "content": user_message})
            
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0.7,
                max_tokens=300
            )
            
            bot_response = response.choices[0].message.content.strip()
            logger.info(f"Generated response: {bot_response[:100]}...")
            return bot_response
            
        except Exception as e:
            logger.error(f"Error generating response: {str(e)}")
            return "I apologize, but I'm having trouble responding right now. Please try again."
    
    def handle_greeting(self):
        """Generate a friendly greeting response"""
        greetings = [
            "👋 Hello! I'm Scout. Tell me what you want to find and your budget.",
            "Hi! 🔎 I can search for cars, computers, electronics, furniture, tools, and more. What are you hunting for?",
            "Hey! 👋 Describe the item, location, condition, and price range you want.",
            "Hello! ✨ What should I look for on the configured marketplaces?"
        ]
        import random
        return random.choice(greetings)
    
    def handle_off_topic(self, user_message):
        """Handle requests outside legal marketplace-item search."""
        return """I can help find legal second-hand goods such as cars, computers, electronics, furniture, tools, and collectibles. I can't assist with prohibited goods or unrelated requests. What item would you like me to search for?"""
    
    def handle_question(self, user_message, conversation_history=None):
        """Handle general questions about the service"""
        return self.generate_response(user_message, conversation_history)
    
    def suggest_car_search_help(self):
        """Provide marketplace search guidance (legacy method name)."""
        return """🔎 **How to Search:**

Just tell me what you're looking for in natural language! For example:

• "M2 MacBook Air under $700 near Oakland"
• "Toyota Camry under $20,000 with low mileage"
• "Ergonomic office chair in good condition"
• "Sony mirrorless camera within 25 miles"
• "Cordless drill set under $150"

I'll search our listings and show you the best matches! What would you like to find?"""
