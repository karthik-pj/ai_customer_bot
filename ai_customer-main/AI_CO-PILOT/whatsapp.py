# import os
# import time
# import logging
# from twilio.rest import Client
# from qdrant_client import QdrantClient
# import groq
# from dotenv import load_dotenv

# # Load environment variables
# load_dotenv()

# # Configure logging
# logging.basicConfig(
#     level=logging.INFO,
#     format='%(asctime)s - %(levelname)s - %(message)s'
# )
# logger = logging.getLogger(__name__)

# class WhatsAppRAGService:
#     def __init__(self):
#         # Initialize clients
#         self.twilio_client = Client(
#             os.getenv('TWILIO_ACCOUNT_SID'),
#             os.getenv('TWILIO_AUTH_TOKEN')
#         )
#         self.groq_client = groq.Groq(api_key=os.getenv('GROQ_API_KEY'))
#         self.qdrant_client = QdrantClient(
#             url=os.getenv('QDRANT_URL'),
#             api_key=os.getenv('QDRANT_API_KEY')
#         )
        
#         self.collection_name = os.getenv('QDRANT_COLLECTION_NAME', 'ai-copilot-collection')
#         self.whatsapp_number = 'whatsapp:+14155238886'  # Twilio sandbox number
        
#         # Track processed messages
#         self.processed_messages = set()
        
#         logger.info("✅ WhatsApp RAG Service initialized")
    
#     def create_sentence_embedding(self, text):
#         """Create embedding for 384 dimensions"""
#         try:
#             import hashlib
#             embedding = []
#             for i in range(384):
#                 seed = text.lower() + str(i)
#                 hash_val = int(hashlib.md5(seed.encode()).hexdigest(), 16)
#                 embedding.append((hash_val % 1000) / 1000.0)
#             return embedding
#         except Exception as e:
#             logger.error(f"Embedding error: {e}")
#             return [0.1] * 384
    
#     def search_qdrant(self, query, limit=5):
#         """Search Qdrant for relevant documents"""
#         try:
#             query_embedding = self.create_sentence_embedding(query)
#             search_results = self.qdrant_client.query_points(
#                 collection_name=self.collection_name,
#                 query=query_embedding,
#                 limit=limit
#             )
#             return search_results.points
#         except Exception as e:
#             logger.error(f"Qdrant search error: {e}")
#             return []
    
#     def generate_response(self, question, context_docs):
#         """Generate response using Groq with Qdrant context"""
#         try:
#             # Prepare context
#             context_parts = []
#             for doc in context_docs:
#                 if hasattr(doc, 'payload') and doc.payload:
#                     text = doc.payload.get('chunk_text', '')
#                     if text.strip():
#                         context_parts.append(text)
            
#             context = "\n\n".join(context_parts) if context_parts else "No relevant documents found."
            
#             prompt = f"""Use this context to answer the question. If context doesn't help, say you don't know.

# Context: {context}

# Question: {question}

# Answer:"""
            
#             completion = self.groq_client.chat.completions.create(
#                 model="llama-3.1-8b-instant",
#                 messages=[{"role": "user", "content": prompt}],
#                 temperature=0.7,
#                 max_tokens=500
#             )
            
#             return completion.choices[0].message.content
            
#         except Exception as e:
#             logger.error(f"Response generation error: {e}")
#             return "I'm having trouble processing your question. Please try again."
    
#     def process_message(self, user_message):
#         """Process message through RAG pipeline"""
#         try:
#             logger.info(f"Processing: {user_message}")
            
#             # Search Qdrant
#             search_results = self.search_qdrant(user_message)
            
#             # Generate response
#             response = self.generate_response(user_message, search_results)
            
#             return response
            
#         except Exception as e:
#             logger.error(f"Message processing error: {e}")
#             return "Sorry, I encountered an error. Please try again."
    
#     def get_unread_messages(self, lookback_minutes=5):
#         """Get unread WhatsApp messages from Twilio"""
#         try:
#             from datetime import datetime, timedelta
            
#             # Calculate time range
#             since_time = datetime.utcnow() - timedelta(minutes=lookback_minutes)
            
#             # Get messages
#             messages = self.twilio_client.messages.list(
#                 date_sent_after=since_time,
#                 to=self.whatsapp_number
#             )
            
#             unread_messages = []
#             for msg in messages:
#                 # Only process inbound messages we haven't seen
#                 if (msg.direction == 'inbound' and 
#                     msg.sid not in self.processed_messages and 
#                     msg.body and
#                     'join' not in msg.body.lower()):  # Skip join messages
#                     unread_messages.append(msg)
            
#             return unread_messages
            
#         except Exception as e:
#             logger.error(f"Error fetching messages: {e}")
#             return []
    
#     def send_whatsapp_reply(self, to_number, message):
#         """Send reply via WhatsApp"""
#         try:
#             # Format the number correctly
#             if not to_number.startswith('whatsapp:'):
#                 to_number = f'whatsapp:{to_number}'
            
#             # Truncate long messages
#             if len(message) > 1500:
#                 message = message[:1497] + "..."
            
#             sent_msg = self.twilio_client.messages.create(
#                 body=message,
#                 from_=self.whatsapp_number,
#                 to=to_number
#             )
#             return sent_msg.sid
#         except Exception as e:
#             logger.error(f"Error sending message: {e}")
#             return None
    
#     def process_unread_messages(self):
#         """Process all unread messages"""
#         unread_messages = self.get_unread_messages()
        
#         if unread_messages:
#             logger.info(f"📨 Found {len(unread_messages)} new message(s)")
            
#             for message in unread_messages:
#                 logger.info(f"📩 From {message.from_}: {message.body}")
                
#                 # Process through RAG
#                 response = self.process_message(message.body)
                
#                 # Send reply
#                 message_sid = self.send_whatsapp_reply(message.from_, response)
                
#                 if message_sid:
#                     # Mark as processed
#                     self.processed_messages.add(message.sid)
#                     logger.info(f"✅ Replied to {message.from_}")
#                 else:
#                     logger.error(f"❌ Failed to send reply to {message.from_}")
#         else:
#             logger.info("📭 No new messages")
        
#         return len(unread_messages)
    
#     def run_continuous(self, check_interval=30):
#         """Run the service continuously"""
#         logger.info("🔄 Starting WhatsApp RAG Service...")
#         logger.info(f"⏰ Checking for new messages every {check_interval} seconds")
#         logger.info("🛑 Press Ctrl+C to stop")
        
#         try:
#             while True:
#                 try:
#                     self.process_unread_messages()
#                     time.sleep(check_interval)
#                 except Exception as e:
#                     logger.error(f"Error in main loop: {e}")
#                     time.sleep(60)  # Wait longer if error occurs
                    
#         except KeyboardInterrupt:
#             logger.info("🛑 Service stopped by user")

# # Main execution
# if __name__ == "__main__":
#     service = WhatsAppRAGService()
#     service.run_continuous()



import os
import time
import logging
from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
from qdrant_client import QdrantClient
import groq
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

class WhatsAppRAGBot:
    def __init__(self):
        # Initialize clients
        self.qdrant_client = QdrantClient(
            url=os.getenv('QDRANT_URL'),
            api_key=os.getenv('QDRANT_API_KEY')
        )
        self.groq_client = groq.Groq(api_key=os.getenv('GROQ_API_KEY'))
        self.collection_name = os.getenv('QDRANT_COLLECTION_NAME', 'ai-copilot-collection')
        
        logger.info("✅ WhatsApp RAG Bot initialized")
    
    def create_sentence_embedding(self, text):
        """Create embedding for 384 dimensions"""
        try:
            import hashlib
            embedding = []
            for i in range(384):
                seed = text.lower() + str(i)
                hash_val = int(hashlib.md5(seed.encode()).hexdigest(), 16)
                embedding.append((hash_val % 1000) / 1000.0)
            return embedding
        except Exception as e:
            logger.error(f"Embedding error: {e}")
            return [0.1] * 384
    
    def search_qdrant(self, query, limit=5):
        """Search Qdrant for relevant documents"""
        try:
            query_embedding = self.create_sentence_embedding(query)
            search_results = self.qdrant_client.query_points(
                collection_name=self.collection_name,
                query=query_embedding,
                limit=limit
            )
            return search_results.points
        except Exception as e:
            logger.error(f"Qdrant search error: {e}")
            return []
    
    def generate_response(self, question, context_docs):
        """Generate response using Groq with Qdrant context"""
        try:
            # Prepare context
            context_parts = []
            for doc in context_docs:
                if hasattr(doc, 'payload') and doc.payload:
                    text = doc.payload.get('chunk_text', '')
                    if text.strip():
                        context_parts.append(text)
            
            context = "\n\n".join(context_parts) if context_parts else "No relevant documents found."
            
            prompt = f"""Use this context to answer the question. If context doesn't help, say you don't know.

Context: {context}

Question: {question}

Answer:"""
            
            completion = self.groq_client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=500
            )
            
            return completion.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Response generation error: {e}")
            return "I'm having trouble processing your question. Please try again."
    
    def process_message(self, user_message):
        """Process message through RAG pipeline"""
        try:
            logger.info(f"Processing: {user_message}")
            
            # Search Qdrant
            search_results = self.search_qdrant(user_message)
            
            # Generate response
            response = self.generate_response(user_message, search_results)
            
            return response
            
        except Exception as e:
            logger.error(f"Message processing error: {e}")
            return "Sorry, I encountered an error. Please try again."

# Initialize the bot
bot = WhatsAppRAGBot()

@app.route("/webhook", methods=["POST"])
def whatsapp_webhook():
    """Webhook endpoint for Twilio WhatsApp messages"""
    try:
        # Get incoming message from Twilio
        incoming_msg = request.values.get('Body', '').strip()
        from_number = request.values.get('From', '')
        
        logger.info(f"📱 Received from {from_number}: {incoming_msg}")
        
        if not incoming_msg:
            return str(MessagingResponse().message("Please send a text message."))
        
        # Skip join messages
        if 'join' in incoming_msg.lower():
            logger.info("⏭️ Skipping join message")
            return str(MessagingResponse().message("Welcome! Please ask your questions."))
        
        # Process message through Qdrant RAG pipeline
        response_text = bot.process_message(incoming_msg)
        
        # Create Twilio response - THIS REPLACES THE DEFAULT MESSAGE
        twiml_response = MessagingResponse()
        twiml_response.message(response_text)
        
        return str(twiml_response)
        
    except Exception as e:
        logger.error(f"❌ Webhook error: {e}")
        error_response = MessagingResponse()
        error_response.message("Sorry, a technical error occurred. Please try again later.")
        return str(error_response)

@app.route("/", methods=["GET"])
def home():
    return "✅ WhatsApp RAG Bot is Running! Webhook: /webhook"

if __name__ == "__main__":
    print("🚀 Starting WhatsApp RAG Bot...")
    print("📞 Webhook URL: http://localhost:8000/webhook")
    print("💡 Make sure to:")
    print("   1. Run: ssh -R 80:localhost:8000 nokey@localhost.run")
    print("   2. Update Twilio webhook with the URL you get")
    print("   3. Send a WhatsApp message to test!")
    
    app.run(host="0.0.0.0", port=8000, debug=False)