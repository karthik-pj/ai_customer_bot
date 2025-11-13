# import os
# import PyPDF2
# from docx import Document
# import uuid
# from config import Config

# class FileProcessor:
#     def __init__(self):
#         self.chunk_size = Config.CHUNK_SIZE
#         self.chunk_overlap = Config.CHUNK_OVERLAP
    
#     def process_file(self, file_path):
#         """Process different file types and extract text"""
#         file_name = os.path.basename(file_path)
#         file_type = file_name.split('.')[-1].lower()
#         file_size = os.path.getsize(file_path)
        
#         content = ""
        
#         try:
#             if file_type == 'pdf':
#                 content = self._read_pdf(file_path)
#             elif file_type in ['docx', 'doc']:
#                 content = self._read_docx(file_path)
#             elif file_type == 'txt':
#                 content = self._read_txt(file_path)
#             else:
#                 raise ValueError(f"Unsupported file type: {file_type}")
#         except Exception as e:
#             print(f"Error reading file {file_name}: {e}")
#             content = ""
        
#         chunks = self._chunk_text(content) if content else []
        
#         return {
#             'file_name': file_name,
#             'file_type': file_type,
#             'file_size': file_size,
#             'content': content,
#             'chunks': chunks
#         }
    
#     def _read_pdf(self, file_path):
#         """Extract text from PDF file"""
#         text = ""
#         try:
#             with open(file_path, 'rb') as file:
#                 pdf_reader = PyPDF2.PdfReader(file)
#                 for page in pdf_reader.pages:
#                     text += page.extract_text() + "\n"
#         except Exception as e:
#             print(f"Error reading PDF: {e}")
#         return text
    
#     def _read_docx(self, file_path):
#         """Extract text from DOCX file"""
#         text = ""
#         try:
#             doc = Document(file_path)
#             for paragraph in doc.paragraphs:
#                 text += paragraph.text + "\n"
#         except Exception as e:
#             print(f"Error reading DOCX: {e}")
#         return text
    
#     def _read_txt(self, file_path):
#         """Read text from TXT file"""
#         try:
#             with open(file_path, 'r', encoding='utf-8') as file:
#                 return file.read()
#         except:
#             try:
#                 with open(file_path, 'r', encoding='latin-1') as file:
#                     return file.read()
#             except Exception as e:
#                 print(f"Error reading TXT: {e}")
#                 return ""
    
#     def _chunk_text(self, text):
#         """Split text into overlapping chunks"""
#         if not text:
#             return []
        
#         words = text.split()
#         chunks = []
        
#         for i in range(0, len(words), self.chunk_size - self.chunk_overlap):
#             chunk_words = words[i:i + self.chunk_size]
#             chunk_text = ' '.join(chunk_words)
            
#             if chunk_text.strip():
#                 chunks.append({
#                     'chunk_id': len(chunks),
#                     'text': chunk_text
#                 })
        
#         return chunks
    
#     def generate_point_id(self, file_name, chunk_id):
#         """Generate unique point ID for Qdrant"""
#         return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{file_name}_{chunk_id}"))





import os
import uuid
from typing import Dict, List, Any
import PyPDF2
from docx import Document

class FileProcessor:
    def __init__(self):
        self.chunk_size = 1000
        self.chunk_overlap = 100
    
    def generate_point_id(self, file_name: str, chunk_id: int) -> str:
        """Generate unique point ID for Qdrant"""
        return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{file_name}_{chunk_id}"))
    
    def process_file(self, file_path: str) -> Dict[str, Any]:
        """Process uploaded file and extract text"""
        file_name = os.path.basename(file_path)
        file_extension = file_name.split('.')[-1].lower()
        
        try:
            if file_extension == 'pdf':
                content = self._read_pdf(file_path)
            elif file_extension in ['docx', 'doc']:
                content = self._read_docx(file_path)
            elif file_extension == 'txt':
                content = self._read_txt(file_path)
            else:
                content = ""
            
            chunks = self._chunk_text(content)
            
            return {
                'file_name': file_name,
                'file_type': file_extension,
                'file_size': os.path.getsize(file_path),
                'content': content,
                'chunks': chunks
            }
            
        except Exception as e:
            print(f"Error processing file {file_name}: {e}")
            return {
                'file_name': file_name,
                'file_type': file_extension,
                'file_size': 0,
                'content': "",
                'chunks': []
            }
    
    def _read_pdf(self, file_path: str) -> str:
        """Extract text from PDF file"""
        text = ""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
        except Exception as e:
            print(f"Error reading PDF: {e}")
        return text
    
    def _read_docx(self, file_path: str) -> str:
        """Extract text from DOCX file"""
        text = ""
        try:
            doc = Document(file_path)
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
        except Exception as e:
            print(f"Error reading DOCX: {e}")
        return text
    
    def _read_txt(self, file_path: str) -> str:
        """Read text from TXT file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except:
            try:
                with open(file_path, 'r', encoding='latin-1') as file:
                    return file.read()
            except Exception as e:
                print(f"Error reading TXT: {e}")
                return ""
    
    def _chunk_text(self, text: str) -> List[Dict[str, Any]]:
        """Split text into chunks for embedding"""
        if not text.strip():
            return []
        
        words = text.split()
        chunks = []
        chunk_id = 0
        
        for i in range(0, len(words), self.chunk_size - self.chunk_overlap):
            chunk_words = words[i:i + self.chunk_size]
            chunk_text = ' '.join(chunk_words)
            
            if chunk_text.strip():
                chunks.append({
                    'chunk_id': chunk_id,
                    'text': chunk_text,
                    'start_word': i,
                    'end_word': i + len(chunk_words)
                })
                chunk_id += 1
        
        return chunks