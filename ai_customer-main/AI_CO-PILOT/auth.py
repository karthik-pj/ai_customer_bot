import smtplib
import random
import string
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from models import db, MFACode
from datetime import datetime, timedelta

class EmailAuth:
    def __init__(self):
        self.smtp_servers = {
            'gmail.com': ('smtp.gmail.com', 587),
            'outlook.com': ('smtp-mail.outlook.com', 587),
            'hotmail.com': ('smtp-mail.outlook.com', 587),
            'live.com': ('smtp-mail.outlook.com', 587),
            'godaddy.com': ('smtpout.secureserver.net', 587)
        }
    
    def get_smtp_server(self, email):
        domain = email.split('@')[-1].lower()
        return self.smtp_servers.get(domain, ('smtp.gmail.com', 587))
    
    def generate_mfa_code(self):
        return ''.join(random.choices(string.digits, k=6))
    
    def send_mfa_code(self, email, name, code):
        try:
            smtp_server, port = self.get_smtp_server(email)
            
            msg = MIMEMultipart()
            msg['From'] = 'noreply@yourcompany.com'
            msg['To'] = email
            msg['Subject'] = 'Your MFA Code for ChatBot Login'
            
            body = f"""
            Hello {name},
            
            Your Multi-Factor Authentication code is: {code}
            
            This code will expire in 5 minutes.
            
            If you didn't request this code, please ignore this email.
            
            Best regards,
            ChatBot Team
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Note: You'll need to configure SMTP credentials in environment variables
            server = smtplib.SMTP(smtp_server, port)
            server.starttls()
            # server.login('your-email@domain.com', 'your-password')  # Configure this
            server.send_message(msg)
            server.quit()
            
            return True
        except Exception as e:
            print(f"Error sending email: {e}")
            return False
    
    def create_mfa_code(self, user_id):
        # Remove any existing MFA codes for this user
        MFACode.query.filter_by(user_id=user_id).delete()
        
        code = self.generate_mfa_code()
        expires_at = datetime.utcnow() + timedelta(minutes=5)
        
        mfa_code = MFACode(
            user_id=user_id,
            code=code,
            expires_at=expires_at
        )
        
        db.session.add(mfa_code)
        db.session.commit()
        
        return code
    
    def verify_mfa_code(self, user_id, code):
        mfa_code = MFACode.query.filter_by(
            user_id=user_id, 
            code=code, 
            is_used=False
        ).first()
        
        if not mfa_code:
            return False
        
        if datetime.utcnow() > mfa_code.expires_at:
            return False
        
        mfa_code.is_used = True
        db.session.commit()
        
        return True