import imaplib
import smtplib
import email
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone, timedelta
import time
import groq
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
import hashlib
from sentence_transformers import SentenceTransformer
from config import Config

# ===== CONFIGURATION =====
IMAP_SERVER = Config.IMAP_SERVER
IMAP_PORT = Config.IMAP_PORT
SMTP_SERVER = Config.SMTP_SERVER
SMTP_PORT = Config.SMTP_PORT

YOUR_EMAIL = Config.SENDER_EMAIL
YOUR_APP_PASSWORD = Config.SENDER_PASSWORD
GROQ_API_KEY = Config.GROQ_API_KEY

# Qdrant Cloud Configuration
QDRANT_URL = Config.QDRANT_URL
QDRANT_API_KEY = Config.QDRANT_API_KEY
COLLECTION_NAME = Config.COLLECTION_NAME

# Store the last check time
last_check_time = None

# Initialize clients
groq_client = groq.Groq(api_key=GROQ_API_KEY)
qdrant_client = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')

def initialize_qdrant_collection():
    """Initialize Qdrant collection if it doesn't exist"""
    try:
        collections = qdrant_client.get_collections().collections
        collection_names = [col.name for col in collections]
        
        if COLLECTION_NAME not in collection_names:
            qdrant_client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=VectorParams(size=384, distance=Distance.COSINE),
            )
            print(f"Created new collection: {COLLECTION_NAME}")
        else:
            print(f"Collection {COLLECTION_NAME} already exists")
            
    except Exception as e:
        print(f"Error initializing Qdrant collection: {e}")

def get_text_embedding(text):
    """Generate embedding for text"""
    return embedding_model.encode(text).tolist()

def search_knowledge_base(query, top_k=3):
    """Search Qdrant for relevant information"""
    try:
        query_embedding = get_text_embedding(query)
        
        search_results = qdrant_client.query_points(
            collection_name=COLLECTION_NAME,
            query=query_embedding,
            limit=top_k
        )
        
        relevant_context = []
        for result in search_results.points:
            if result.score > 0.3:  # Similarity threshold
                relevant_context.append({
                    "text": result.payload["text"],
                    "score": result.score,
                    "metadata": result.payload.get("metadata", {})
                })
        
        return relevant_context
        
    except Exception as e:
        print(f"Error searching knowledge base: {e}")
        return []

def get_ai_reply_with_rag(sender_name, original_subject, original_body):
    """
    Uses RAG to fetch relevant context from Qdrant, then generates AI reply
    WITHOUT storing the email conversation
    """
    try:
        # Search for relevant context based on email content
        search_query = f"{original_subject} {original_body}"
        relevant_context = search_knowledge_base(search_query, top_k=3)
        
        # Prepare context string
        context_text = ""
        if relevant_context:
            context_text = "\n\nRelevant Information from Knowledge Base:\n"
            for i, ctx in enumerate(relevant_context, 1):
                context_text += f"{i}. {ctx['text']} (score: {ctx['score']:.2f})\n"
        
        prompt = f"""
        You are an AI assistant managing the inbox for {YOUR_EMAIL}.
        Below is a new email you have received. Use the provided context to draft a accurate, helpful, and professional reply.

        Sender: {sender_name}
        Subject: {original_subject}

        Email Body:
        {original_body}
        {context_text}

        Instructions for your reply:
        1. Be polite and context-aware.
        2. Use the relevant information from the knowledge base if available.
        3. If the email is a simple greeting, acknowledge it warmly.
        4. If it's a question, provide a helpful answer using the context.
        5. If the context doesn't contain relevant information, be honest about it.
        6. Keep the reply to 2-3 sentences unless more detail is necessary.
        7. Sign off appropriately.

        Your Reply:
        """
        
        chat_completion = groq_client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model="llama-3.1-8b-instant",
            temperature=0.7,
            max_tokens=300
        )
        return chat_completion.choices[0].message.content
        
    except Exception as e:
        print(f"Error getting AI reply: {e}")
        return None

def get_fallback_reply(sender_name, original_subject, original_body):
    """
    Fallback reply without RAG when Qdrant/Groq fails
    """
    return f"""
    Hi {sender_name.split()[0] if sender_name.split() else 'there'},

    Thank you for your email regarding "{original_subject}". I have received your message and will get back to you as soon as possible.

    Best regards,
    {YOUR_EMAIL.split('@')[0]}
    """

def process_new_emails():
    """
    The main function that connects to the inbox, finds new emails since last check,
    and generates/sends AI replies using RAG WITHOUT storing conversations.
    """
    global last_check_time
    
    current_time = datetime.now(timezone.utc)
    
    # For first run, check emails from last 10 minutes only
    if last_check_time is None:
        last_check_time = current_time - timedelta(minutes=10)
    
    print(f"Checking for new emails since: {last_check_time.strftime('%H:%M:%S')}")

    try:
        # Connect to the IMAP server
        mail = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
        mail.login(YOUR_EMAIL, YOUR_APP_PASSWORD)
        mail.select("inbox")

        # Search for UNSEEN emails since our last check
        since_date = last_check_time.strftime("%d-%b-%Y")
        search_criteria = f'(UNSEEN SINCE "{since_date}")'
        
        status, email_ids = mail.search(None, search_criteria)
        
        if status != 'OK':
            print("Failed to search emails.")
            mail.close()
            mail.logout()
            return

        email_id_list = email_ids[0].split()

        if not email_id_list:
            print("No new emails found.")
            mail.close()
            mail.logout()
            last_check_time = current_time
            return

        print(f"🎯 Found {len(email_id_list)} new email(s) to process.")

        # Connect to SMTP server for sending replies
        smtp_connection = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        smtp_connection.starttls()
        smtp_connection.login(YOUR_EMAIL, YOUR_APP_PASSWORD)

        for e_id in email_id_list:
            # Fetch the email data
            status, msg_data = mail.fetch(e_id, '(RFC822)')
            if status != 'OK':
                print(f"Failed to fetch email ID {e_id}")
                continue

            # Parse the email content
            raw_email = msg_data[0][1]
            msg = email.message_from_bytes(raw_email)

            # Extract key details
            subject = msg["subject"] or "(No Subject)"
            sender = email.utils.parseaddr(msg["from"])[1]
            sender_name = email.utils.parseaddr(msg["from"])[0] or sender

            print(f"✉️ Processing email from: {sender} | Subject: {subject}")

            # Get the email body
            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    content_type = part.get_content_type()
                    content_disposition = str(part.get("Content-Disposition"))
                    if content_type == "text/plain" and "attachment" not in content_disposition:
                        try:
                            body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                            break
                        except:
                            continue
            else:
                content_type = msg.get_content_type()
                if content_type == "text/plain":
                    try:
                        body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
                    except:
                        body = "Could not decode email content"

            # Skip if body is empty
            if not body.strip():
                print(f"  - Skipping email with empty body")
                continue

            # Generate and Send AI Reply using RAG
            print(f"  - 🤖 Generating AI reply with RAG...")
            ai_reply_body = get_ai_reply_with_rag(sender_name, subject, body)
            
            # Fallback if AI fails
            if not ai_reply_body:
                print(f"  - ⚠️  RAG failed, using fallback reply...")
                ai_reply_body = get_fallback_reply(sender_name, subject, body)

            if ai_reply_body:
                # Create the reply message
                reply_msg = MIMEMultipart()
                reply_msg["From"] = YOUR_EMAIL
                reply_msg["To"] = sender
                reply_msg["Subject"] = f"Re: {subject}"

                # Add the AI-generated body
                reply_msg.attach(MIMEText(ai_reply_body, "plain"))

                # Send the email
                smtp_connection.sendmail(YOUR_EMAIL, sender, reply_msg.as_string())
                print(f"  ✅ Successfully sent reply to {sender}")
                
                # REMOVED: No longer storing email conversations
                # The system only retrieves from knowledge base, doesn't store emails
                
                # Mark as read to avoid processing again
                mail.store(e_id, '+FLAGS', '\\Seen')
            else:
                print(f"  ❌ Failed to generate reply for {sender}")

        # Close connections
        smtp_connection.quit()
        mail.close()
        mail.logout()
        
        # Update last check time after processing
        last_check_time = current_time
        print(f"✅ Email check completed at: {datetime.now().strftime('%H:%M:%S')}")

    except Exception as e:
        print(f"❌ An error occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("🚀 Starting AI Email Agent with RAG (1-minute checks)...")
    
    # Initialize Qdrant
    print("📚 Initializing Qdrant database...")
    initialize_qdrant_collection()
    
    print("✅ System ready! Monitoring emails every minute...")
    print("📧 Email automation: RETRIEVES from knowledge base, does NOT store conversations")
    print("Press Ctrl+C to stop the script\n")
    
    # Main loop with 1-minute intervals
    loop_count = 0
    
    try:
        while True:
            loop_count += 1
            current_time = datetime.now().strftime('%H:%M:%S')
            print(f"\n🕒 Check #{loop_count} at {current_time}")
            
            # Process new emails
            process_new_emails()
            
            print("⏳ Waiting for 1 minute...")
            
            # Sleep for 1 minute with progress dots
            for i in range(6):  # 6 intervals of 10 seconds = 60 seconds
                time.sleep(10)
                print(".", end="", flush=True)
            
            print()  # New line after progress dots
            
    except KeyboardInterrupt:
        print("\n\n🛑 Script stopped by user. Goodbye!")