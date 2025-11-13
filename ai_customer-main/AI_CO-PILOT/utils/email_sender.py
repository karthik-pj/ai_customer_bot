import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import Config
from typing import Tuple
import json

class EmailSender:
    def __init__(self, groq_client=None):
        self.smtp_server = Config.SMTP_SERVER
        self.smtp_port = Config.SMTP_PORT
        self.sender_email = Config.SENDER_EMAIL
        self.sender_password = Config.SENDER_PASSWORD
        self.groq_client = groq_client
    
    def send_email(self, to_email: str, subject: str, body: str, from_email: str = None, from_name: str = None) -> Tuple[bool, str]:
        """Send email using SMTP - can send from user's email or system email"""
        try:
            # Determine sender details
            actual_sender_email = from_email or self.sender_email
            sender_password = self.sender_password
            
            if not all([self.smtp_server, actual_sender_email, sender_password]):
                return False, "Email configuration not complete"
            
            # Create message
            message = MIMEMultipart()
            
            # Set sender details
            if from_name and from_email:
                message['From'] = f'{from_name} <{actual_sender_email}>'
            else:
                message['From'] = actual_sender_email
                
            message['To'] = to_email
            message['Subject'] = subject
            
            # Add body to email
            message.attach(MIMEText(body, 'html'))
            
            # Create server connection and send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, sender_password)
                server.send_message(message)
            
            return True, "Email sent successfully"
            
        except Exception as e:
            return False, f"Failed to send email: {str(e)}"
    
    def create_contextual_email(self, recipient_email: str, prompt: str, sender_name: str = None, sender_email: str = None) -> Tuple[str, str]:
        """Create contextual email using AI based on prompt context"""
        if self.groq_client:
            return self._generate_ai_email(recipient_email, prompt, sender_email)
        else:
            return self._generate_basic_email(recipient_email, prompt)
    
    def _generate_ai_email(self, recipient_email: str, prompt: str, sender_email: str = None) -> Tuple[str, str]:
        """Generate human-like email using AI understanding the prompt context"""
        try:
            # AI prompt for natural email generation
            email_prompt = f"""
            You are a professional email writer. Based on the user's request, write a complete, natural-sounding email that a human would send.

            USER REQUEST: {prompt}
            RECIPIENT: {recipient_email}

            CRITICAL INSTRUCTIONS:
            1. DO NOT simply repeat or rephrase the user's request. Create a complete, natural email.
            2. Generate a professional and appropriate email subject line
            3. Write a full email body that sounds like it was written by a human
            4. Include proper greeting, main content, and closing
            5. ALWAYS use "Best regards, AI Assistant" as the signature - NEVER use any other name
            6. Make the email flow naturally and professionally
            7. Add appropriate details to make it complete and realistic
            8. Use proper email etiquette and formatting
            9. Understand the context and purpose of the email from the user's request
            10. Write as if you are the AI Assistant sending the email directly

            EXAMPLES:

            User Request: "Send email to client@company.com about project delay"
            Good Response: 
            Subject: Update on Project Timeline
            Body: Dear [Client], I hope this email finds you well. I'm writing to inform you that we're experiencing a slight delay in the project timeline due to unforeseen circumstances. We're working diligently to get back on track and will provide a revised schedule by end of week. Thank you for your understanding. Best regards, AI Assistant

            User Request: "Email team about Friday meeting cancellation"
            Good Response:
            Subject: Friday Team Meeting Cancelled
            Body: Hello team, Unfortunately, we need to cancel Friday's team meeting due to scheduling conflicts. We'll reschedule for next week and share the new time shortly. Please continue with your current tasks. Best regards, AI Assistant

            User Request: "Ask john@example.com for feedback on proposal"
            Good Response:
            Subject: Request for Feedback - Project Proposal
            Body: Hi John, I hope you're doing well. I'm sharing the project proposal we discussed and would greatly appreciate your feedback when you have a moment. Please let me know if you have any questions or suggestions. Looking forward to hearing your thoughts! Best regards, AI Assistant

            Now create a natural, human-written email based on this request:

            USER REQUEST: {prompt}
            RECIPIENT: {recipient_email}

            Return your response in this exact JSON format:
            {{
                "subject": "Natural Email Subject",
                "body": "<p>Complete human-written email content with proper HTML formatting and 'Best regards, AI Assistant' signature</p>"
            }}
            """

            # Call Groq API
            chat_completion = self.groq_client.chat.completions.create(
                messages=[
                    {
                        "role": "system", 
                        "content": """You are an expert email writer who creates natural, human-sounding emails. 
                        Transform user requests into complete, professional emails that don't just repeat the request.
                        ALWAYS use "Best regards, AI Assistant" as the signature in every email.
                        Add appropriate details, context, and natural language to make emails sound authentic."""
                    },
                    {
                        "role": "user", 
                        "content": email_prompt
                    }
                ],
                model=Config.GROQ_MODEL,
                temperature=0.8,
                max_tokens=1024,
                response_format={"type": "json_object"}
            )
            
            # Parse the response
            response_content = chat_completion.choices[0].message.content
            email_data = json.loads(response_content)
            
            subject = email_data.get('subject', 'Important Update')
            body = email_data.get('body', self._generate_basic_email_body(prompt))
            
            # Ensure body includes "Best regards, AI Assistant" signature
            if "Best regards, AI Assistant" not in body:
                body = self._add_ai_signature(body)
            
            return subject, body

        except Exception as e:
            print(f"Error generating AI email: {e}")
            return self._generate_basic_email(recipient_email, prompt)
    
    def _generate_basic_email(self, recipient_email: str, prompt: str) -> Tuple[str, str]:
        """Generate basic email when AI is not available"""
        subject = self._generate_subject(prompt)
        body = self._generate_basic_email_body(prompt)
        return subject, body
    
    def _generate_basic_email_body(self, prompt: str) -> str:
        """Generate basic email body with AI Assistant signature"""
        return f"""
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
    <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
        <p>Hello,</p>
        
        <p>This email was generated by the AI Assistant based on your request:</p>
        
        <div style="background: #f8f9fa; padding: 15px; border-left: 4px solid #10b981; margin: 20px 0;">
            <p style="margin: 0; font-style: italic;">"{prompt}"</p>
        </div>
        
        <p>If you need any modifications or additional information, please don't hesitate to reach out.</p>
        
        <p>Best regards,<br>
        <strong>AI Assistant</strong></p>
    </div>
</body>
</html>
"""
    
    def _add_ai_signature(self, body: str) -> str:
        """Add AI Assistant signature to email body"""
        signature = """
        <p>Best regards,<br>
        <strong>AI Assistant</strong></p>
        """
        
        # Add signature before closing body tag
        if '</body>' in body:
            body = body.replace('</body>', f'{signature}</body>')
        else:
            body += signature
            
        return body
    
    def _generate_subject(self, prompt: str) -> str:
        """Generate email subject from prompt"""
        prompt_lower = prompt.lower()
        
        if any(word in prompt_lower for word in ['work status', 'progress', 'update']):
            return "Update on Your Request"
        elif any(word in prompt_lower for word in ['meeting', 'schedule']):
            return "Meeting Update"
        elif any(word in prompt_lower for word in ['project', 'task']):
            return "Project Update"
        elif any(word in prompt_lower for word in ['urgent', 'important', 'asap']):
            return "Important Update"
        elif any(word in prompt_lower for word in ['question', 'query', 'help']):
            return "Response to Your Inquiry"
        elif any(word in prompt_lower for word in ['feedback', 'review']):
            return "Follow-up on Your Request"
        elif any(word in prompt_lower for word in ['deadline', 'extension']):
            return "Update on Timeline"
        elif any(word in prompt_lower for word in ['thank', 'thanks', 'appreciate']):
            return "Thank You"
        else:
            # Extract key context for subject
            words = prompt.split()[:6]
            subject = " ".join(words)
            if len(subject) > 50:
                subject = subject[:47] + "..."
            return subject if subject else "Update from AI Assistant"