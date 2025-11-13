# import re
# import json
# from datetime import datetime, timedelta
# from typing import Dict, List, Any, Tuple  # Ensure these imports are present
# import logging

# class AssistantTools:
#     def __init__(self):
#         self.email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    
#     def extract_email(self, text: str) -> List[str]:
#         """Extract email addresses from text"""
#         return re.findall(self.email_pattern, text)
    
#     def parse_email_request(self, text: str) -> Dict[str, Any]:
#         """Simple email request parsing - just extract email and keep original prompt"""
#         extracted_emails = self.extract_email(text)
        
#         return {
#             'action': 'send_email',
#             'to_email': extracted_emails[0] if extracted_emails else None,
#             'original_prompt': text,
#             'extracted_emails': extracted_emails
#         }
    
#     def generate_response_template(self, intent: str, data: Dict[str, Any]) -> str:
#         """Generate response templates for different intents"""
#         templates = {
#             'email_sent': "✅ **Email Sent Successfully!**\n\nI've analyzed your request and sent a professionally crafted email to `{email}`.\n\n**Subject:** {subject}\n\nThe email has been tailored to match the context and tone of your request.",
#             'email_failed': "❌ **Email Delivery Failed**\n\nI couldn't send the email to `{email}`.\n\n**Error:** {error}",
#             'no_email_found': "❌ **Email Address Required**\n\nI couldn't find a valid email address in your message. Please include an email address like:\n\n• `email@example.com`\n• Or specify who you want to email",
#             'help': """
# 🤖 **AI Assistant - Universal Email System**

# I can send professional emails for ANY context! Just tell me:

# **Basic Format:**
# "Send email to [email] about [anything]"

# **Examples:**
# • "Send email to john@company.com about the project deadline"
# • "Email sarah@gmail.com to check if she received the documents"
# • "Send urgent email to support@company.com about the website issue"
# • "Email team@company.com about tomorrow's meeting agenda"
# • "Send casual email to friend@gmail.com to catch up"

# **I'll automatically:**
# • Analyze the context and tone
# • Create appropriate subject line
# • Write professional content
# • Adapt to formal/casual tone as needed

# Just include an email address and what you want to say!
#             """.strip()
#         }
        
#         return templates.get(intent, "I'll help you with that.").format(**data)



import re
from typing import Dict, Any

class AssistantTools:
    def __init__(self):
        self.response_templates = {
            'email_sent': "✅ Email successfully sent to {email} with subject: '{subject}'",
            'email_failed': "❌ Failed to send email to {email}. Error: {error}",
            'no_email_found': "❌ I couldn't find an email address in your message. Please specify who you'd like to email.",
            'task_created': "✅ Task created successfully: {task_details}",
            'help': """
🤖 **AI Assistant Capabilities:**

📧 **Email Automation**
• Send professional emails automatically
• Work status updates
• Progress reports

📚 **Document Q&A**
• Ask questions about uploaded documents
• Get instant answers from your knowledge base
• Multi-document analysis

Simply tell me what you'd like to do!
"""
        }
    
    def parse_email_request(self, message: str) -> Dict[str, Any]:
        """Parse email request from user message"""
        # Simple email extraction
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, message)
        
        return {
            'to_email': emails[0] if emails else None,
            'original_prompt': message,
            'subject': self._extract_subject(message),
            'body_hint': self._extract_body_hint(message)
        }
    
    def _extract_subject(self, message: str) -> str:
        """Extract potential email subject from message"""
        # Simple subject extraction
        if 'about' in message.lower():
            parts = message.lower().split('about')
            if len(parts) > 1:
                return parts[1].strip().capitalize()
        return "Update from AI Assistant"
    
    def _extract_body_hint(self, message: str) -> str:
        """Extract potential email body content from message"""
        # Remove email addresses and common phrases
        cleaned_message = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '', message)
        cleaned_message = re.sub(r'\b(send|email|mail to|to)\b', '', cleaned_message, flags=re.IGNORECASE)
        return cleaned_message.strip()
    
    def generate_response_template(self, template_type: str, data: Dict[str, Any]) -> str:
        """Generate response using template"""
        template = self.response_templates.get(template_type, "I've completed your request.")
        return template.format(**data)