# from flask import Flask, render_template, request, jsonify
# from groq import Groq
# from qdrant_client import QdrantClient
# from qdrant_client.models import Distance, VectorParams, PointStruct
# from sentence_transformers import SentenceTransformer
# import os
# import uuid
# from werkzeug.utils import secure_filename
# from config import Config
# from utils.file_processor import FileProcessor
# from utils.assistant_tools import AssistantTools
# from typing import Dict, List, Any, Tuple

# # Try to import EmailSender with error handling
# try:
#     from utils.email_sender import EmailSender
# except ImportError as e:
#     print(f"Warning: EmailSender import failed: {e}")
#     # Create a dummy EmailSender class for fallback
#     class EmailSender:
#         def __init__(self):
#             self.smtp_server = None
#             self.sender_email = None
#             self.sender_password = None
        
#         def send_email(self, to_email, subject, body):
#             return False, "Email functionality not available"
        
#         def create_email_template(self, template_type, **kwargs):
#             return "Email functionality not available"

# app = Flask(__name__)
# app.config.from_object(Config)

# # Create upload directory
# os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

# # Initialize clients
# try:
#     groq_client = Groq(api_key=Config.GROQ_API_KEY)
#     qdrant_client = QdrantClient(
#         url=Config.QDRANT_URL,
#         api_key=Config.QDRANT_API_KEY,
#     )
#     embedding_model = SentenceTransformer(Config.EMBEDDING_MODEL)
#     email_sender = EmailSender()
#     assistant_tools = AssistantTools()
#     print("All clients and tools initialized successfully")
# except Exception as e:
#     print(f"Error initializing clients: {e}")

# def allowed_file(filename):
#     """Check if file extension is allowed"""
#     return '.' in filename and \
#            filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

# class AIChatbot:
#     def __init__(self):
#         self.embedding_model = embedding_model
#         self.groq_client = groq_client
#         self.qdrant_client = qdrant_client
#         self.collection_name = Config.COLLECTION_NAME
#         self.file_processor = FileProcessor()
#         self.email_sender = email_sender
#         self.assistant_tools = assistant_tools
        
#         # Create collection if it doesn't exist
#         self._initialize_collection()
    
#     def _initialize_collection(self):
#         """Initialize Qdrant collection"""
#         try:
#             collections = self.qdrant_client.get_collections().collections
#             collection_names = [col.name for col in collections]
            
#             if self.collection_name not in collection_names:
#                 self.qdrant_client.create_collection(
#                     collection_name=self.collection_name,
#                     vectors_config=VectorParams(
#                         size=384,  # all-MiniLM-L6-v2 embedding size
#                         distance=Distance.COSINE
#                     )
#                 )
#                 print(f"Collection '{self.collection_name}' created successfully")
#             else:
#                 print(f"Collection '{self.collection_name}' already exists")
#         except Exception as e:
#             print(f"Error initializing collection: {e}")
    
#     def detect_intent(self, message: str) -> str:
#         """Detect user intent from message"""
#         message_lower = message.lower()
        
#         # Email-related intents
#         email_keywords = ['send email', 'send mail', 'email to', 'mail to', 'work status', 'progress update']
#         if any(keyword in message_lower for keyword in email_keywords):
#             return 'send_email'
        
#         # Task-related intents
#         task_keywords = ['remind me', 'create task', 'set reminder', 'due date']
#         if any(keyword in message_lower for keyword in task_keywords):
#             return 'create_task'
        
#         # Help intent
#         help_keywords = ['help', 'what can you do', 'capabilities', 'features']
#         if any(keyword in message_lower for keyword in help_keywords):
#             return 'help'
        
#         # Document Q&A intent
#         return 'document_qa'
    
#     def process_email_request(self, message: str) -> Dict[str, Any]:
#         """Process email sending request with universal email generation"""
#         try:
#             # Parse email request
#             email_data = self.assistant_tools.parse_email_request(message)
            
#             if not email_data['to_email']:
#                 return {
#                     'success': False,
#                     'message': self.assistant_tools.generate_response_template('no_email_found', {}),
#                     'action': 'email'
#                 }
            
#             # Create contextual email based on the entire prompt
#             subject, email_body = self.email_sender.create_contextual_email(
#                 recipient_email=email_data['to_email'],
#                 prompt=email_data['original_prompt']
#             )
            
#             # Send email
#             success, result_msg = self.email_sender.send_email(
#                 to_email=email_data['to_email'],
#                 subject=subject,
#                 body=email_body
#             )
            
#             if success:
#                 return {
#                     'success': True,
#                     'message': self.assistant_tools.generate_response_template('email_sent', {
#                         'email': email_data['to_email'],
#                         'subject': subject
#                     }),
#                     'action': 'email'
#                 }
#             else:
#                 return {
#                     'success': False,
#                     'message': self.assistant_tools.generate_response_template('email_failed', {
#                         'email': email_data['to_email'],
#                         'error': result_msg
#                     }),
#                     'action': 'email'
#                 }
                
#         except Exception as e:
#             return {
#                 'success': False,
#                 'message': f"Error processing email request: {str(e)}",
#                 'action': 'email'
#             }
    
#     def get_embedding(self, text):
#         """Generate embeddings for text"""
#         if not text.strip():
#             return [0.0] * 384
#         return self.embedding_model.encode(text).tolist()
    
#     def search_similar(self, query, limit=5):
#         """Search for similar documents in Qdrant"""
#         try:
#             query_embedding = self.get_embedding(query)
            
#             search_result = self.qdrant_client.search(
#                 collection_name=self.collection_name,
#                 query_vector=query_embedding,
#                 limit=limit,
#                 with_payload=True
#             )
            
#             return [
#                 {
#                     'content': hit.payload.get('chunk_text', ''),
#                     'file_name': hit.payload.get('file_name', ''),
#                     'chunk_id': hit.payload.get('chunk_id', ''),
#                     'score': hit.score
#                 }
#                 for hit in search_result
#             ]
#         except Exception as e:
#             print(f"Error searching similar documents: {e}")
#             return []
    
    
#     def generate_rag_response(self, query, context):
#         """Generate response using Groq API with RAG context or normal conversational response"""
#         try:
#             # List of casual greetings or small-talk queries
#             casual_queries = [
#                 "hi", "hello", "hey", "how are you", "who am i", 
#                 "what's up", "good morning", "good afternoon", "good evening"
#             ]
            
#             # If no context or query is a casual greeting, respond like a normal AI assistant
#             if not context or query.lower().strip() in casual_queries:
#                 prompt = f"""You are a friendly AI assistant. 
#     Respond naturally and helpfully to the user's message.

#     User: {query}
#     AI:"""
#             else:
#                 # RAG-based prompt with context
#                 context_text = "\n\n".join([
#                     f"From {doc.get('file_name', 'Unknown')} (Relevance: {doc.get('score', 0):.2f}):\n{doc.get('content', '')}"
#                     for doc in context
#                 ])
                
#                 prompt = f"""You are a helpful AI assistant.

#     Based on the following context from uploaded documents, provide a concise and accurate answer to the user's question.
#     If the context does not contain enough information, answer based on your own knowledge like a helpful AI assistant.
#     If the indirect query arrives you should analyze whole document to find relevant information like a human would.
#     Maximum try to give a direct answer instead saying Based on the context from the uploaded documents, I can provide a concise and accurate answer to your question and Based on the provided context like this.
#     If someone says their name to you just greet them with their name.
#     Suppose any user ask about you just answer them you are an AI Customer Support Co-Pilot Assistant.
#     If someone asks about the documents they have uploaded just inform them that you can help answer questions based on the content of those documents.
#     Context:
#     {context_text}

#     Question: {query}"""

#             # Call Groq API
#             chat_completion = self.groq_client.chat.completions.create(
#                 messages=[
#                     {"role": "system", "content": "You are a helpful AI assistant."},
#                     {"role": "user", "content": prompt}
#                 ],
#                 model=Config.GROQ_MODEL,
#                 temperature=0.3,
#                 max_tokens=1024
#             )
            
#             return chat_completion.choices[0].message.content

#         except Exception as e:
#             print(f"Error generating response: {e}")
#             return "I apologize, but I'm having trouble generating a response right now."

    
#     def process_message(self, message: str) -> Dict[str, Any]:
#         """Main message processing function"""
#         intent = self.detect_intent(message)
        
#         if intent == 'send_email':
#             return self.process_email_request(message)
        
#         elif intent == 'create_task':
#             return self.process_task_request(message)
        
#         elif intent == 'help':
#             return {
#                 'success': True,
#                 'message': self.assistant_tools.generate_response_template('help', {}),
#                 'action': 'help'
#             }
        
#         else:  # document_qa
#             context = self.search_similar(message)
#             response = self.generate_rag_response(message, context)
            
#             return {
#                 'success': True,
#                 'message': response,
#                 'action': 'qa',
#                 'context_used': len(context) > 0,
#                 'sources': list(set([doc['file_name'] for doc in context]))[:3]
#             }
    
#     def add_document_chunks(self, file_data):
#         """Add document chunks to Qdrant"""
#         try:
#             points = []
            
#             for chunk in file_data['chunks']:
#                 if not chunk['text'].strip():
#                     continue
                    
#                 embedding = self.get_embedding(chunk['text'])
                
#                 point_id = self.file_processor.generate_point_id(
#                     file_data['file_name'], 
#                     chunk['chunk_id']
#                 )
                
#                 point = PointStruct(
#                     id=point_id,
#                     vector=embedding,
#                     payload={
#                         "file_name": file_data['file_name'],
#                         "file_type": file_data['file_type'],
#                         "file_size": file_data['file_size'],
#                         "chunk_text": chunk['text'],
#                         "chunk_id": chunk['chunk_id'],
#                         "total_chunks": len(file_data['chunks'])
#                     }
#                 )
#                 points.append(point)
            
#             if not points:
#                 return False, "No valid text chunks found in the document"
            
#             operation_info = self.qdrant_client.upsert(
#                 collection_name=self.collection_name,
#                 wait=True,
#                 points=points
#             )
            
#             return True, f"Successfully processed {file_data['file_name']} and added {len(points)} chunks to knowledge base"
#         except Exception as e:
#             print(f"Error adding document chunks: {e}")
#             return False, str(e)
    
#     def process_uploaded_file(self, file_path, filename):
#         """Process an uploaded file and add to knowledge base"""
#         try:
#             file_data = self.file_processor.process_file(file_path)
            
#             if not file_data['content']:
#                 return False, f"Could not extract text from {filename}"
            
#             if not file_data['chunks']:
#                 return False, f"No valid text chunks could be created from {filename}"
            
#             success, message = self.add_document_chunks(file_data)
            
#             try:
#                 os.remove(file_path)
#             except:
#                 pass
            
#             return success, message
            
#         except Exception as e:
#             return False, f"Error processing {filename}: {str(e)}"
    
#     def get_collection_stats(self):
#         """Get statistics about the knowledge base"""
#         try:
#             collection_info = self.qdrant_client.get_collection(self.collection_name)
#             count_result = self.qdrant_client.count(
#                 collection_name=self.collection_name,
#                 exact=True
#             )
            
#             return {
#                 'total_points': count_result.count,
#                 'vectors_count': collection_info.vectors_count,
#                 'status': collection_info.status
#             }
#         except Exception as e:
#             return {}

# # Initialize chatbot
# chatbot = AIChatbot()

# @app.route('/')
# def index():
#     return render_template('index.html')

# @app.route('/chat', methods=['POST'])
# def chat():
#     try:
#         data = request.get_json()
#         user_message = data.get('message', '').strip()
        
#         if not user_message:
#             return jsonify({'error': 'Empty message'}), 400
        
#         # Process message with AI assistant
#         result = chatbot.process_message(user_message)
        
#         return jsonify(result)
        
#     except Exception as e:
#         print(f"Error in chat endpoint: {e}")
#         return jsonify({
#             'success': False,
#             'message': 'Sorry, I encountered an error while processing your message.',
#             'action': 'error'
#         }), 500

# @app.route('/upload', methods=['POST'])
# def upload_files():
#     """Handle multiple file uploads"""
#     try:
#         if 'files' not in request.files:
#             return jsonify({'error': 'No files provided'}), 400
        
#         files = request.files.getlist('files')
#         if not files or all(file.filename == '' for file in files):
#             return jsonify({'error': 'No files selected'}), 400
        
#         results = []
#         successful_uploads = 0
        
#         for file in files:
#             if file and allowed_file(file.filename):
#                 filename = secure_filename(file.filename)
#                 file_path = os.path.join(Config.UPLOAD_FOLDER, filename)
#                 file.save(file_path)
                
#                 success, message = chatbot.process_uploaded_file(file_path, filename)
                
#                 if success:
#                     successful_uploads += 1
                
#                 results.append({
#                     'filename': filename,
#                     'success': success,
#                     'message': message
#                 })
#             else:
#                 results.append({
#                     'filename': file.filename,
#                     'success': False,
#                     'message': f'File type not allowed. Supported types: {", ".join(Config.ALLOWED_EXTENSIONS)}'
#                 })
        
#         stats = chatbot.get_collection_stats()
        
#         return jsonify({
#             'results': results,
#             'stats': stats,
#             'successful_uploads': successful_uploads
#         })
        
#     except Exception as e:
#         print(f"Error in upload endpoint: {e}")
#         return jsonify({'error': 'Internal server error'}), 500

# @app.route('/stats')
# def get_stats():
#     """Get knowledge base statistics"""
#     try:
#         stats = chatbot.get_collection_stats()
#         return jsonify(stats)
#     except Exception as e:
#         return jsonify({'error': 'Internal server error'}), 500

# @app.route('/health')
# def health():
#     """Health check endpoint"""
#     try:
#         groq_client.models.list()
#         qdrant_client.get_collections()
        
#         return jsonify({
#             'status': 'healthy',
#             'groq_connected': True,
#             'qdrant_connected': True,
#             'email_configured': bool(Config.SENDER_EMAIL and Config.SENDER_PASSWORD)
#         })
#     except Exception as e:
#         return jsonify({
#             'status': 'unhealthy',
#             'error': str(e)
#         }), 500

# if __name__ == '__main__':
#     app.run(debug=True, host='0.0.0.0', port=5000)







from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from groq import Groq
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from sentence_transformers import SentenceTransformer
import os
import uuid
import sqlite3
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config
from utils.file_processor import FileProcessor
from utils.assistant_tools import AssistantTools
from typing import Dict, List, Any, Tuple

# Try to import EmailSender with error handling
try:
    from utils.email_sender import EmailSender
except ImportError as e:
    print(f"Warning: EmailSender import failed: {e}")
    # Create a dummy EmailSender class for fallback
    class EmailSender:
        def __init__(self):
            self.smtp_server = None
            self.sender_email = None
            self.sender_password = None
        
        def send_email(self, to_email, subject, body):
            return False, "Email functionality not available"
        
        def create_email_template(self, template_type, **kwargs):
            return "Email functionality not available"

        def create_contextual_email(self, recipient_email, prompt):
            return "Subject", "Email body"

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = Config.SECRET_KEY

# Create upload directory
os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

# Initialize database
def init_db():
    conn = sqlite3.connect(Config.DATABASE_URL)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Insert admin user if not exists
    cursor.execute('''
        INSERT OR IGNORE INTO users (email, password, role, name)
        VALUES (?, ?, ?, ?)
    ''', (
        Config.ADMIN_EMAIL, 
        generate_password_hash(Config.ADMIN_PASSWORD), 
        'admin', 
        'Administrator'
    ))
    
    conn.commit()
    conn.close()

# Initialize clients
try:
    groq_client = Groq(api_key=Config.GROQ_API_KEY)
    qdrant_client = QdrantClient(
        url=Config.QDRANT_URL,
        api_key=Config.QDRANT_API_KEY,
    )
    embedding_model = SentenceTransformer(Config.EMBEDDING_MODEL)
    email_sender = EmailSender()
    assistant_tools = AssistantTools()
    print("All clients and tools initialized successfully")
except Exception as e:
    print(f"Error initializing clients: {e}")

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

class AIChatbot:
    def __init__(self):
        self.embedding_model = embedding_model
        self.groq_client = groq_client
        self.qdrant_client = qdrant_client
        self.collection_name = Config.COLLECTION_NAME
        self.file_processor = FileProcessor()
        self.email_sender = email_sender
        self.assistant_tools = assistant_tools
        
        # Create collection if it doesn't exist
        self._initialize_collection()
    
    def _initialize_collection(self):
        """Initialize Qdrant collection"""
        try:
            collections = self.qdrant_client.get_collections().collections
            collection_names = [col.name for col in collections]
            
            if self.collection_name not in collection_names:
                self.qdrant_client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=384,  # all-MiniLM-L6-v2 embedding size
                        distance=Distance.COSINE
                    )
                )
                print(f"Collection '{self.collection_name}' created successfully")
            else:
                print(f"Collection '{self.collection_name}' already exists")
        except Exception as e:
            print(f"Error initializing collection: {e}")
    
    def detect_intent(self, message: str) -> str:
        """Detect user intent from message"""
        message_lower = message.lower()
        
        # Email-related intents
        email_keywords = ['send email', 'send mail', 'email to', 'mail to', 'work status', 'progress update']
        if any(keyword in message_lower for keyword in email_keywords):
            return 'send_email'
        
        # Task-related intents
        task_keywords = ['remind me', 'create task', 'set reminder', 'due date']
        if any(keyword in message_lower for keyword in task_keywords):
            return 'create_task'
        
        # Help intent
        help_keywords = ['help', 'what can you do', 'capabilities', 'features']
        if any(keyword in message_lower for keyword in help_keywords):
            return 'help'
        
        # Document Q&A intent
        return 'document_qa'
    
    def process_email_request(self, message: str) -> Dict[str, Any]:
        """Process email sending request with universal email generation"""
        try:
            # Parse email request
            email_data = self.assistant_tools.parse_email_request(message)
            
            if not email_data['to_email']:
                return {
                    'success': False,
                    'message': self.assistant_tools.generate_response_template('no_email_found', {}),
                    'action': 'email'
                }
            
            # Create contextual email based on the entire prompt
            subject, email_body = self.email_sender.create_contextual_email(
                recipient_email=email_data['to_email'],
                prompt=email_data['original_prompt']
            )
            
            # Send email
            success, result_msg = self.email_sender.send_email(
                to_email=email_data['to_email'],
                subject=subject,
                body=email_body
            )
            
            if success:
                return {
                    'success': True,
                    'message': self.assistant_tools.generate_response_template('email_sent', {
                        'email': email_data['to_email'],
                        'subject': subject
                    }),
                    'action': 'email'
                }
            else:
                return {
                    'success': False,
                    'message': self.assistant_tools.generate_response_template('email_failed', {
                        'email': email_data['to_email'],
                        'error': result_msg
                    }),
                    'action': 'email'
                }
                
        except Exception as e:
            return {
                'success': False,
                'message': f"Error processing email request: {str(e)}",
                'action': 'email'
            }
    
    def process_task_request(self, message: str) -> Dict[str, Any]:
        """Process task creation request"""
        try:
            return {
                'success': True,
                'message': "Task functionality will be implemented soon.",
                'action': 'task'
            }
        except Exception as e:
            return {
                'success': False,
                'message': f"Error creating task: {str(e)}",
                'action': 'task'
            }
    
    def get_embedding(self, text):
        """Generate embeddings for text"""
        if not text.strip():
            return [0.0] * 384
        return self.embedding_model.encode(text).tolist()
    
    def search_similar(self, query, limit=5):
        """Search for similar documents in Qdrant"""
        try:
            query_embedding = self.get_embedding(query)
            
            search_result = self.qdrant_client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                limit=limit,
                with_payload=True
            )
            
            return [
                {
                    'content': hit.payload.get('chunk_text', ''),
                    'file_name': hit.payload.get('file_name', ''),
                    'chunk_id': hit.payload.get('chunk_id', ''),
                    'score': hit.score
                }
                for hit in search_result
            ]
        except Exception as e:
            print(f"Error searching similar documents: {e}")
            return []
    
    def generate_rag_response(self, query, context):
        """Generate response using Groq API with RAG context or normal conversational response"""
        try:
            # Get current user from session
            user_name = session.get('user_name', 'there')
            
            # List of casual greetings or small-talk queries
            casual_queries = [
                "hi", "hello", "hey", "how are you", "who am i", 
                "what's up", "good morning", "good afternoon", "good evening"
            ]
            
            # If no context or query is a casual greeting, respond like a normal AI assistant
            if not context or query.lower().strip() in casual_queries:
                prompt = f"""You are a friendly AI assistant. 
    Respond naturally and helpfully to the user's message. The user's name is {user_name}.

    User: {query}
    AI:"""
            else:
                # RAG-based prompt with context
                context_text = "\n\n".join([
                    f"From {doc.get('file_name', 'Unknown')} (Relevance: {doc.get('score', 0):.2f}):\n{doc.get('content', '')}"
                    for doc in context
                ])
                
                prompt = f"""You are a helpful AI assistant.

    Based on the following context from uploaded documents, provide a concise and accurate answer to the user's question.
    If the context does not contain enough information, answer based on your own knowledge like a helpful AI assistant.
    If the indirect query arrives you should analyze whole document to find relevant information like a human would.
    Maximum try to give a direct answer instead saying Based on the context from the uploaded documents, I can provide a concise and accurate answer to your question and Based on the provided context like this.
    If the user introduces themselves (e.g., 'I'm Karthik', 'My name is Karthik'), greet them warmly by name (e.g., 'Hi Karthik! Nice to meet you.'). Do not confuse introductions with questions like 'Who is Karthik?'. 
    Suppose any user ask about you just answer them you are an AI Customer Support Co-Pilot Assistant.
    When a user's message clearly indicates the end of the conversation, you must end your response with a polite farewell. Signs a conversation is ending include: The user says "Thank you," "Thanks," "That's all," "I'm done," "Bye," etc. The user's question is fully answered and their response has a closing tone.
    If someone asks about the documents they have uploaded just inform them that you can help answer questions based on the content of those documents.
    Context:
    {context_text}

    Question: {query}"""

            # Call Groq API
            chat_completion = self.groq_client.chat.completions.create(
                messages=[
                    {"role": "system", "content": "You are a helpful AI assistant."},
                    {"role": "user", "content": prompt}
                ],
                model=Config.GROQ_MODEL,
                temperature=0.3,
                max_tokens=1024
            )
            
            return chat_completion.choices[0].message.content

        except Exception as e:
            print(f"Error generating response: {e}")
            return "I apologize, but I'm having trouble generating a response right now."

    
    def process_message(self, message: str) -> Dict[str, Any]:
        """Main message processing function"""
        intent = self.detect_intent(message)
        
        if intent == 'send_email':
            return self.process_email_request(message)
        
        elif intent == 'create_task':
            return self.process_task_request(message)
        
        elif intent == 'help':
            return {
                'success': True,
                'message': self.assistant_tools.generate_response_template('help', {}),
                'action': 'help'
            }
        
        else:  # document_qa
            context = self.search_similar(message)
            response = self.generate_rag_response(message, context)
            
            return {
                'success': True,
                'message': response,
                'action': 'qa',
                'context_used': len(context) > 0,
                'sources': list(set([doc['file_name'] for doc in context]))[:3]
            }
    
    def add_document_chunks(self, file_data):
        """Add document chunks to Qdrant"""
        try:
            points = []
            
            for chunk in file_data['chunks']:
                if not chunk['text'].strip():
                    continue
                    
                embedding = self.get_embedding(chunk['text'])
                
                point_id = self.file_processor.generate_point_id(
                    file_data['file_name'], 
                    chunk['chunk_id']
                )
                
                point = PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload={
                        "file_name": file_data['file_name'],
                        "file_type": file_data['file_type'],
                        "file_size": file_data['file_size'],
                        "chunk_text": chunk['text'],
                        "chunk_id": chunk['chunk_id'],
                        "total_chunks": len(file_data['chunks'])
                    }
                )
                points.append(point)
            
            if not points:
                return False, "No valid text chunks found in the document"
            
            operation_info = self.qdrant_client.upsert(
                collection_name=self.collection_name,
                wait=True,
                points=points
            )
            
            return True, f"Successfully processed {file_data['file_name']} and added {len(points)} chunks to knowledge base"
        except Exception as e:
            print(f"Error adding document chunks: {e}")
            return False, str(e)
    
    def process_uploaded_file(self, file_path, filename):
        """Process an uploaded file and add to knowledge base"""
        try:
            file_data = self.file_processor.process_file(file_path)
            
            if not file_data['content']:
                return False, f"Could not extract text from {filename}"
            
            if not file_data['chunks']:
                return False, f"No valid text chunks could be created from {filename}"
            
            success, message = self.add_document_chunks(file_data)
            
            try:
                os.remove(file_path)
            except:
                pass
            
            return success, message
            
        except Exception as e:
            return False, f"Error processing {filename}: {str(e)}"
    
    def get_collection_stats(self):
        """Get statistics about the knowledge base"""
        try:
            collection_info = self.qdrant_client.get_collection(self.collection_name)
            count_result = self.qdrant_client.count(
                collection_name=self.collection_name,
                exact=True
            )
            
            return {
                'total_points': count_result.count,
                'vectors_count': collection_info.vectors_count,
                'status': collection_info.status
            }
        except Exception as e:
            return {}

# Initialize chatbot
chatbot = AIChatbot()

# Authentication routes
@app.route('/', methods=['GET'])
def index():
    """Redirect to login page"""
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        conn = sqlite3.connect(Config.DATABASE_URL)
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        user = cursor.fetchone()
        conn.close()
        
        if user and check_password_hash(user[2], password):
            session['user_id'] = user[0]
            session['user_email'] = user[1]
            session['user_role'] = user[3]
            session['user_name'] = user[4]
            session['logged_in'] = True
            
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='Invalid credentials')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    
    if session.get('user_role') == 'admin':
        return redirect(url_for('admin_dashboard'))
    else:
        return redirect(url_for('staff_chatbot'))

@app.route('/admin')
def admin_dashboard():
    if not session.get('logged_in') or session.get('user_role') != 'admin':
        return redirect(url_for('login'))
    
    # Get all users for admin management
    conn = sqlite3.connect(Config.DATABASE_URL)
    cursor = conn.cursor()
    cursor.execute('SELECT id, email, role, name, created_at FROM users')
    users = cursor.fetchall()
    conn.close()
    
    stats = chatbot.get_collection_stats()
    
    return render_template('admin_dashboard.html', 
                         users=users, 
                         stats=stats,
                         user_name=session.get('user_name'))

@app.route('/staff')
def staff_chatbot():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    
    return render_template('staff_chatbot.html', user_name=session.get('user_name'))

# User management routes (admin only)
@app.route('/admin/users', methods=['GET', 'POST'])
def manage_users():
    if not session.get('logged_in') or session.get('user_role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    if request.method == 'POST':
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        name = data.get('name')
        role = data.get('role', 'staff')
        
        conn = sqlite3.connect(Config.DATABASE_URL)
        cursor = conn.cursor()
        try:
            cursor.execute('''
                INSERT INTO users (email, password, role, name)
                VALUES (?, ?, ?, ?)
            ''', (email, generate_password_hash(password), role, name))
            conn.commit()
            user_id = cursor.lastrowid
            conn.close()
            
            return jsonify({'success': True, 'user_id': user_id})
        except sqlite3.IntegrityError:
            conn.close()
            return jsonify({'error': 'User already exists'}), 400
    
    # GET request - return all users
    conn = sqlite3.connect(Config.DATABASE_URL)
    cursor = conn.cursor()
    cursor.execute('SELECT id, email, role, name, created_at FROM users')
    users = cursor.fetchall()
    conn.close()
    
    users_list = []
    for user in users:
        users_list.append({
            'id': user[0],
            'email': user[1],
            'role': user[2],
            'name': user[3],
            'created_at': user[4]
        })
    
    return jsonify(users_list)

@app.route('/admin/users/<int:user_id>', methods=['PUT', 'DELETE'])
def user_operations(user_id):
    if not session.get('logged_in') or session.get('user_role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    conn = sqlite3.connect(Config.DATABASE_URL)
    cursor = conn.cursor()
    
    if request.method == 'PUT':
        data = request.get_json()
        email = data.get('email')
        name = data.get('name')
        role = data.get('role')
        
        cursor.execute('''
            UPDATE users SET email = ?, name = ?, role = ? WHERE id = ?
        ''', (email, name, role, user_id))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True})
    
    elif request.method == 'DELETE':
        # Prevent admin from deleting themselves
        if user_id == session.get('user_id'):
            conn.close()
            return jsonify({'error': 'Cannot delete your own account'}), 400
        
        cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True})

# Chat and upload routes (protected)
@app.route('/chat', methods=['POST'])
def chat():
    if not session.get('logged_in'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        data = request.get_json()
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return jsonify({'error': 'Empty message'}), 400
        
        # Process message with AI assistant
        result = chatbot.process_message(user_message)
        
        return jsonify(result)
        
    except Exception as e:
        print(f"Error in chat endpoint: {e}")
        return jsonify({
            'success': False,
            'message': 'Sorry, I encountered an error while processing your message.',
            'action': 'error'
        }), 500

@app.route('/upload', methods=['POST'])
def upload_files():
    """Handle multiple file uploads - Admin only"""
    if not session.get('logged_in') or session.get('user_role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    try:
        if 'files' not in request.files:
            return jsonify({'error': 'No files provided'}), 400
        
        files = request.files.getlist('files')
        if not files or all(file.filename == '' for file in files):
            return jsonify({'error': 'No files selected'}), 400
        
        results = []
        successful_uploads = 0
        
        for file in files:
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                file_path = os.path.join(Config.UPLOAD_FOLDER, filename)
                file.save(file_path)
                
                success, message = chatbot.process_uploaded_file(file_path, filename)
                
                if success:
                    successful_uploads += 1
                
                results.append({
                    'filename': filename,
                    'success': success,
                    'message': message
                })
            else:
                results.append({
                    'filename': file.filename,
                    'success': False,
                    'message': f'File type not allowed. Supported types: {", ".join(Config.ALLOWED_EXTENSIONS)}'
                })
        
        stats = chatbot.get_collection_stats()
        
        return jsonify({
            'results': results,
            'stats': stats,
            'successful_uploads': successful_uploads
        })
        
    except Exception as e:
        print(f"Error in upload endpoint: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/stats')
def get_stats():
    """Get knowledge base statistics"""
    if not session.get('logged_in'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        stats = chatbot.get_collection_stats()
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/health')
def health():
    """Health check endpoint"""
    try:
        groq_client.models.list()
        qdrant_client.get_collections()
        
        return jsonify({
            'status': 'healthy',
            'groq_connected': True,
            'qdrant_connected': True,
            'email_configured': bool(Config.SENDER_EMAIL and Config.SENDER_PASSWORD)
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 500

# Initialize database on startup
init_db()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)




# from flask import Flask, render_template, request, jsonify, session, redirect, url_for
# from groq import Groq
# from qdrant_client import QdrantClient
# from qdrant_client.models import Distance, VectorParams, PointStruct
# from sentence_transformers import SentenceTransformer
# import os
# import uuid
# import sqlite3
# from werkzeug.utils import secure_filename
# from werkzeug.security import generate_password_hash, check_password_hash
# from config import Config
# from utils.file_processor import FileProcessor
# from utils.assistant_tools import AssistantTools
# from typing import Dict, List, Any, Tuple

# # Try to import EmailSender with error handling
# try:
#     from utils.email_sender import EmailSender
# except ImportError as e:
#     print(f"Warning: EmailSender import failed: {e}")
#     # Create a dummy EmailSender class for fallback
#     class EmailSender:
#         def __init__(self):
#             self.smtp_server = None
#             self.sender_email = None
#             self.sender_password = None
        
#         def send_email(self, to_email, subject, body):
#             return False, "Email functionality not available"
        
#         def create_email_template(self, template_type, **kwargs):
#             return "Email functionality not available"

#         def create_contextual_email(self, recipient_email, prompt):
#             return "Automated Email", f"""
#             This is an automated email generated by the AI Assistant.
            
#             Original request: {prompt}
            
#             Note: Email functionality is currently disabled. Please configure email settings to enable this feature.
#             """

# app = Flask(__name__)
# app.config.from_object(Config)
# app.secret_key = Config.SECRET_KEY

# # Create upload directory
# os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

# # Initialize database
# def init_db():
#     conn = sqlite3.connect(Config.DATABASE_URL)
#     cursor = conn.cursor()
#     cursor.execute('''
#         CREATE TABLE IF NOT EXISTS users (
#             id INTEGER PRIMARY KEY AUTOINCREMENT,
#             email TEXT UNIQUE NOT NULL,
#             password TEXT NOT NULL,
#             role TEXT NOT NULL,
#             name TEXT NOT NULL,
#             created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
#         )
#     ''')
    
#     # Insert admin user if not exists
#     cursor.execute('''
#         INSERT OR IGNORE INTO users (email, password, role, name)
#         VALUES (?, ?, ?, ?)
#     ''', (
#         Config.ADMIN_EMAIL, 
#         generate_password_hash(Config.ADMIN_PASSWORD), 
#         'admin', 
#         'Administrator'
#     ))
    
#     conn.commit()
#     conn.close()

# # Initialize clients
# try:
#     groq_client = Groq(api_key=Config.GROQ_API_KEY)
#     qdrant_client = QdrantClient(
#         url=Config.QDRANT_URL,
#         api_key=Config.QDRANT_API_KEY,
#     )
#     embedding_model = SentenceTransformer(Config.EMBEDDING_MODEL)
#     email_sender = EmailSender(groq_client=groq_client)  # Pass Groq client
#     assistant_tools = AssistantTools()
#     print("All clients and tools initialized successfully")
# except Exception as e:
#     print(f"Error initializing clients: {e}")

# def allowed_file(filename):
#     """Check if file extension is allowed"""
#     return '.' in filename and \
#            filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

# class AIChatbot:
#     def __init__(self):
#         self.embedding_model = embedding_model
#         self.groq_client = groq_client
#         self.qdrant_client = qdrant_client
#         self.collection_name = Config.COLLECTION_NAME
#         self.file_processor = FileProcessor()
#         self.email_sender = email_sender
#         self.assistant_tools = assistant_tools
        
#         # Create collection if it doesn't exist
#         self._initialize_collection()
    
#     def _initialize_collection(self):
#         """Initialize Qdrant collection"""
#         try:
#             collections = self.qdrant_client.get_collections().collections
#             collection_names = [col.name for col in collections]
            
#             if self.collection_name not in collection_names:
#                 self.qdrant_client.create_collection(
#                     collection_name=self.collection_name,
#                     vectors_config=VectorParams(
#                         size=384,  # all-MiniLM-L6-v2 embedding size
#                         distance=Distance.COSINE
#                     )
#                 )
#                 print(f"Collection '{self.collection_name}' created successfully")
#             else:
#                 print(f"Collection '{self.collection_name}' already exists")
#         except Exception as e:
#             print(f"Error initializing collection: {e}")
    
#     def detect_intent(self, message: str) -> str:
#         """Detect user intent from message"""
#         message_lower = message.lower()
        
#         # Email-related intents
#         email_keywords = ['send email', 'send mail', 'email to', 'mail to', 'work status', 'progress update']
#         if any(keyword in message_lower for keyword in email_keywords):
#             return 'send_email'
        
#         # Task-related intents
#         task_keywords = ['remind me', 'create task', 'set reminder', 'due date']
#         if any(keyword in message_lower for keyword in task_keywords):
#             return 'create_task'
        
#         # Help intent
#         help_keywords = ['help', 'what can you do', 'capabilities', 'features']
#         if any(keyword in message_lower for keyword in help_keywords):
#             return 'help'
        
#         # Document Q&A intent
#         return 'document_qa'
    
#     def process_email_request(self, message: str) -> Dict[str, Any]:
#         """Process email sending request with AI-generated contextual email"""
#         try:
#             # Parse email request
#             email_data = self.assistant_tools.parse_email_request(message)
            
#             if not email_data['to_email']:
#                 return {
#                     'success': False,
#                     'message': self.assistant_tools.generate_response_template('no_email_found', {}),
#                     'action': 'email'
#                 }
            
#             # Search for relevant context to help with email generation
#             context = self.search_similar(message, limit=3)
            
#             # Create contextual email using AI
#             subject, email_body = self.email_sender.create_contextual_email(
#                 recipient_email=email_data['to_email'],
#                 prompt=email_data['original_prompt'],
#                 context=context
#             )
            
#             # Send email
#             success, result_msg = self.email_sender.send_email(
#                 to_email=email_data['to_email'],
#                 subject=subject,
#                 body=email_body
#             )
            
#             if success:
#                 return {
#                     'success': True,
#                     'message': self.assistant_tools.generate_response_template('email_sent', {
#                         'email': email_data['to_email'],
#                         'subject': subject
#                     }),
#                     'action': 'email'
#                 }
#             else:
#                 return {
#                     'success': False,
#                     'message': self.assistant_tools.generate_response_template('email_failed', {
#                         'email': email_data['to_email'],
#                         'error': result_msg
#                     }),
#                     'action': 'email'
#                 }
                
#         except Exception as e:
#             return {
#                 'success': False,
#                 'message': f"Error processing email request: {str(e)}",
#                 'action': 'email'
#             }
    
#     def process_task_request(self, message: str) -> Dict[str, Any]:
#         """Process task creation request"""
#         try:
#             return {
#                 'success': True,
#                 'message': "Task functionality will be implemented soon.",
#                 'action': 'task'
#             }
#         except Exception as e:
#             return {
#                 'success': False,
#                 'message': f"Error creating task: {str(e)}",
#                 'action': 'task'
#             }
    
#     def get_embedding(self, text):
#         """Generate embeddings for text"""
#         if not text.strip():
#             return [0.0] * 384
#         return self.embedding_model.encode(text).tolist()
    
#     def search_similar(self, query, limit=5):
#         """Search for similar documents in Qdrant"""
#         try:
#             query_embedding = self.get_embedding(query)
            
#             search_result = self.qdrant_client.search(
#                 collection_name=self.collection_name,
#                 query_vector=query_embedding,
#                 limit=limit,
#                 with_payload=True
#             )
            
#             return [
#                 {
#                     'content': hit.payload.get('chunk_text', ''),
#                     'file_name': hit.payload.get('file_name', ''),
#                     'chunk_id': hit.payload.get('chunk_id', ''),
#                     'score': hit.score
#                 }
#                 for hit in search_result
#             ]
#         except Exception as e:
#             print(f"Error searching similar documents: {e}")
#             return []
    
#     def generate_rag_response(self, query, context):
#         """Generate response using Groq API with RAG context or normal conversational response"""
#         try:
#             # Get current user from session
#             user_name = session.get('user_name', 'there')
            
#             # List of casual greetings or small-talk queries
#             casual_queries = [
#                 "hi", "hello", "hey", "how are you", "who am i", 
#                 "what's up", "good morning", "good afternoon", "good evening"
#             ]
            
#             # If no context or query is a casual greeting, respond like a normal AI assistant
#             if not context or query.lower().strip() in casual_queries:
#                 prompt = f"""You are a friendly AI assistant. 
#     Respond naturally and helpfully to the user's message. The user's name is {user_name}.

#     User: {query}
#     AI:"""
#             else:
#                 # RAG-based prompt with context
#                 context_text = "\n\n".join([
#                     f"From {doc.get('file_name', 'Unknown')} (Relevance: {doc.get('score', 0):.2f}):\n{doc.get('content', '')}"
#                     for doc in context
#                 ])
                
#                 prompt = f"""You are a helpful AI assistant.

#     Based on the following context from uploaded documents, provide a concise and accurate answer to the user's question.
#     If the context does not contain enough information, answer based on your own knowledge like a helpful AI assistant.
#     If the indirect query arrives you should analyze whole document to find relevant information like a human would.
#     Maximum try to give a direct answer instead saying Based on the context from the uploaded documents, I can provide a concise and accurate answer to your question and Based on the provided context like this.
#     If the user introduces themselves (e.g., 'I'm Karthik', 'My name is Karthik'), greet them warmly by name (e.g., 'Hi Karthik! Nice to meet you.'). Do not confuse introductions with questions like 'Who is Karthik?'. 
#     Suppose any user ask about you just answer them you are an AI Customer Support Co-Pilot Assistant.
#     When a user's message clearly indicates the end of the conversation, you must end your response with a polite farewell. Signs a conversation is ending include: The user says "Thank you," "Thanks," "That's all," "I'm done," "Bye," etc. The user's question is fully answered and their response has a closing tone.
#     If someone asks about the documents they have uploaded just inform them that you can help answer questions based on the content of those documents.
#     Context:
#     {context_text}

#     Question: {query}"""

#             # Call Groq API
#             chat_completion = self.groq_client.chat.completions.create(
#                 messages=[
#                     {"role": "system", "content": "You are a helpful AI assistant."},
#                     {"role": "user", "content": prompt}
#                 ],
#                 model=Config.GROQ_MODEL,
#                 temperature=0.3,
#                 max_tokens=1024
#             )
            
#             return chat_completion.choices[0].message.content

#         except Exception as e:
#             print(f"Error generating response: {e}")
#             return "I apologize, but I'm having trouble generating a response right now."

    
#     def process_message(self, message: str) -> Dict[str, Any]:
#         """Main message processing function"""
#         intent = self.detect_intent(message)
        
#         if intent == 'send_email':
#             return self.process_email_request(message)
        
#         elif intent == 'create_task':
#             return self.process_task_request(message)
        
#         elif intent == 'help':
#             return {
#                 'success': True,
#                 'message': self.assistant_tools.generate_response_template('help', {}),
#                 'action': 'help'
#             }
        
#         else:  # document_qa
#             context = self.search_similar(message)
#             response = self.generate_rag_response(message, context)
            
#             return {
#                 'success': True,
#                 'message': response,
#                 'action': 'qa',
#                 'context_used': len(context) > 0,
#                 'sources': list(set([doc['file_name'] for doc in context]))[:3]
#             }
    
#     def add_document_chunks(self, file_data):
#         """Add document chunks to Qdrant"""
#         try:
#             points = []
            
#             for chunk in file_data['chunks']:
#                 if not chunk['text'].strip():
#                     continue
                    
#                 embedding = self.get_embedding(chunk['text'])
                
#                 point_id = self.file_processor.generate_point_id(
#                     file_data['file_name'], 
#                     chunk['chunk_id']
#                 )
                
#                 point = PointStruct(
#                     id=point_id,
#                     vector=embedding,
#                     payload={
#                         "file_name": file_data['file_name'],
#                         "file_type": file_data['file_type'],
#                         "file_size": file_data['file_size'],
#                         "chunk_text": chunk['text'],
#                         "chunk_id": chunk['chunk_id'],
#                         "total_chunks": len(file_data['chunks'])
#                     }
#                 )
#                 points.append(point)
            
#             if not points:
#                 return False, "No valid text chunks found in the document"
            
#             operation_info = self.qdrant_client.upsert(
#                 collection_name=self.collection_name,
#                 wait=True,
#                 points=points
#             )
            
#             return True, f"Successfully processed {file_data['file_name']} and added {len(points)} chunks to knowledge base"
#         except Exception as e:
#             print(f"Error adding document chunks: {e}")
#             return False, str(e)
    
#     def process_uploaded_file(self, file_path, filename):
#         """Process an uploaded file and add to knowledge base"""
#         try:
#             file_data = self.file_processor.process_file(file_path)
            
#             if not file_data['content']:
#                 return False, f"Could not extract text from {filename}"
            
#             if not file_data['chunks']:
#                 return False, f"No valid text chunks could be created from {filename}"
            
#             success, message = self.add_document_chunks(file_data)
            
#             try:
#                 os.remove(file_path)
#             except:
#                 pass
            
#             return success, message
            
#         except Exception as e:
#             return False, f"Error processing {filename}: {str(e)}"
    
#     def get_collection_stats(self):
#         """Get statistics about the knowledge base"""
#         try:
#             collection_info = self.qdrant_client.get_collection(self.collection_name)
#             count_result = self.qdrant_client.count(
#                 collection_name=self.collection_name,
#                 exact=True
#             )
            
#             return {
#                 'total_points': count_result.count,
#                 'vectors_count': collection_info.vectors_count,
#                 'status': collection_info.status
#             }
#         except Exception as e:
#             return {}

# # Initialize chatbot
# chatbot = AIChatbot()

# # Authentication routes
# @app.route('/', methods=['GET'])
# def index():
#     """Redirect to login page"""
#     return redirect(url_for('login'))

# @app.route('/login', methods=['GET', 'POST'])
# def login():
#     if request.method == 'POST':
#         email = request.form.get('email')
#         password = request.form.get('password')
        
#         conn = sqlite3.connect(Config.DATABASE_URL)
#         cursor = conn.cursor()
#         cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
#         user = cursor.fetchone()
#         conn.close()
        
#         if user and check_password_hash(user[2], password):
#             session['user_id'] = user[0]
#             session['user_email'] = user[1]
#             session['user_role'] = user[3]
#             session['user_name'] = user[4]
#             session['logged_in'] = True
            
#             return redirect(url_for('dashboard'))
#         else:
#             return render_template('login.html', error='Invalid credentials')
    
#     return render_template('login.html')

# @app.route('/logout')
# def logout():
#     session.clear()
#     return redirect(url_for('login'))

# @app.route('/dashboard')
# def dashboard():
#     if not session.get('logged_in'):
#         return redirect(url_for('login'))
    
#     if session.get('user_role') == 'admin':
#         return redirect(url_for('admin_dashboard'))
#     else:
#         return redirect(url_for('staff_chatbot'))

# @app.route('/admin')
# def admin_dashboard():
#     if not session.get('logged_in') or session.get('user_role') != 'admin':
#         return redirect(url_for('login'))
    
#     # Get all users for admin management
#     conn = sqlite3.connect(Config.DATABASE_URL)
#     cursor = conn.cursor()
#     cursor.execute('SELECT id, email, role, name, created_at FROM users')
#     users = cursor.fetchall()
#     conn.close()
    
#     stats = chatbot.get_collection_stats()
    
#     return render_template('admin_dashboard.html', 
#                          users=users, 
#                          stats=stats,
#                          user_name=session.get('user_name'))

# @app.route('/staff')
# def staff_chatbot():
#     if not session.get('logged_in'):
#         return redirect(url_for('login'))
    
#     return render_template('staff_chatbot.html', user_name=session.get('user_name'))

# # User management routes (admin only)
# @app.route('/admin/users', methods=['GET', 'POST'])
# def manage_users():
#     if not session.get('logged_in') or session.get('user_role') != 'admin':
#         return jsonify({'error': 'Unauthorized'}), 403
    
#     if request.method == 'POST':
#         data = request.get_json()
#         email = data.get('email')
#         password = data.get('password')
#         name = data.get('name')
#         role = data.get('role', 'staff')
        
#         conn = sqlite3.connect(Config.DATABASE_URL)
#         cursor = conn.cursor()
#         try:
#             cursor.execute('''
#                 INSERT INTO users (email, password, role, name)
#                 VALUES (?, ?, ?, ?)
#             ''', (email, generate_password_hash(password), role, name))
#             conn.commit()
#             user_id = cursor.lastrowid
#             conn.close()
            
#             return jsonify({'success': True, 'user_id': user_id})
#         except sqlite3.IntegrityError:
#             conn.close()
#             return jsonify({'error': 'User already exists'}), 400
    
#     # GET request - return all users
#     conn = sqlite3.connect(Config.DATABASE_URL)
#     cursor = conn.cursor()
#     cursor.execute('SELECT id, email, role, name, created_at FROM users')
#     users = cursor.fetchall()
#     conn.close()
    
#     users_list = []
#     for user in users:
#         users_list.append({
#             'id': user[0],
#             'email': user[1],
#             'role': user[2],
#             'name': user[3],
#             'created_at': user[4]
#         })
    
#     return jsonify(users_list)

# @app.route('/admin/users/<int:user_id>', methods=['GET', 'PUT', 'DELETE'])
# def user_operations(user_id):
#     if not session.get('logged_in') or session.get('user_role') != 'admin':
#         return jsonify({'error': 'Unauthorized'}), 403
    
#     conn = sqlite3.connect(Config.DATABASE_URL)
#     cursor = conn.cursor()
    
#     if request.method == 'GET':
#         # Get user details for editing
#         cursor.execute('SELECT id, email, role, name FROM users WHERE id = ?', (user_id,))
#         user = cursor.fetchone()
#         conn.close()
        
#         if user:
#             return jsonify({
#                 'id': user[0],
#                 'email': user[1],
#                 'role': user[2],
#                 'name': user[3]
#             })
#         else:
#             return jsonify({'error': 'User not found'}), 404
    
#     elif request.method == 'PUT':
#         data = request.get_json()
#         email = data.get('email')
#         name = data.get('name')
#         role = data.get('role')
        
#         # Check if password is being updated
#         password = data.get('password')
#         if password:
#             cursor.execute('''
#                 UPDATE users SET email = ?, name = ?, role = ?, password = ? WHERE id = ?
#             ''', (email, name, role, generate_password_hash(password), user_id))
#         else:
#             cursor.execute('''
#                 UPDATE users SET email = ?, name = ?, role = ? WHERE id = ?
#             ''', (email, name, role, user_id))
            
#         conn.commit()
#         conn.close()
        
#         return jsonify({'success': True})
    
#     elif request.method == 'DELETE':
#         # Prevent admin from deleting themselves
#         if user_id == session.get('user_id'):
#             conn.close()
#             return jsonify({'error': 'Cannot delete your own account'}), 400
        
#         cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
#         conn.commit()
#         conn.close()
        
#         return jsonify({'success': True})

# # Chat and upload routes (protected)
# @app.route('/chat', methods=['POST'])
# def chat():
#     if not session.get('logged_in'):
#         return jsonify({'error': 'Unauthorized'}), 401
    
#     try:
#         data = request.get_json()
#         user_message = data.get('message', '').strip()
        
#         if not user_message:
#             return jsonify({'error': 'Empty message'}), 400
        
#         # Process message with AI assistant
#         result = chatbot.process_message(user_message)
        
#         return jsonify(result)
        
#     except Exception as e:
#         print(f"Error in chat endpoint: {e}")
#         return jsonify({
#             'success': False,
#             'message': 'Sorry, I encountered an error while processing your message.',
#             'action': 'error'
#         }), 500

# @app.route('/upload', methods=['POST'])
# def upload_files():
#     """Handle multiple file uploads - Admin only"""
#     if not session.get('logged_in') or session.get('user_role') != 'admin':
#         return jsonify({'error': 'Unauthorized'}), 403
    
#     try:
#         if 'files' not in request.files:
#             return jsonify({'error': 'No files provided'}), 400
        
#         files = request.files.getlist('files')
#         if not files or all(file.filename == '' for file in files):
#             return jsonify({'error': 'No files selected'}), 400
        
#         results = []
#         successful_uploads = 0
        
#         for file in files:
#             if file and allowed_file(file.filename):
#                 filename = secure_filename(file.filename)
#                 file_path = os.path.join(Config.UPLOAD_FOLDER, filename)
#                 file.save(file_path)
                
#                 success, message = chatbot.process_uploaded_file(file_path, filename)
                
#                 if success:
#                     successful_uploads += 1
                
#                 results.append({
#                     'filename': filename,
#                     'success': success,
#                     'message': message
#                 })
#             else:
#                 results.append({
#                     'filename': file.filename,
#                     'success': False,
#                     'message': f'File type not allowed. Supported types: {", ".join(Config.ALLOWED_EXTENSIONS)}'
#                 })
        
#         stats = chatbot.get_collection_stats()
        
#         return jsonify({
#             'results': results,
#             'stats': stats,
#             'successful_uploads': successful_uploads
#         })
        
#     except Exception as e:
#         print(f"Error in upload endpoint: {e}")
#         return jsonify({'error': 'Internal server error'}), 500

# @app.route('/stats')
# def get_stats():
#     """Get knowledge base statistics"""
#     if not session.get('logged_in'):
#         return jsonify({'error': 'Unauthorized'}), 401
    
#     try:
#         stats = chatbot.get_collection_stats()
#         return jsonify(stats)
#     except Exception as e:
#         return jsonify({'error': 'Internal server error'}), 500

# @app.route('/health')
# def health():
#     """Health check endpoint"""
#     try:
#         groq_client.models.list()
#         qdrant_client.get_collections()
        
#         return jsonify({
#             'status': 'healthy',
#             'groq_connected': True,
#             'qdrant_connected': True,
#             'email_configured': bool(Config.SENDER_EMAIL and Config.SENDER_PASSWORD)
#         })
#     except Exception as e:
#         return jsonify({
#             'status': 'unhealthy',
#             'error': str(e)
#         }), 500

# # Initialize database on startup
# init_db()

# if __name__ == '__main__':
#     app.run(debug=True, host='0.0.0.0', port=5000)