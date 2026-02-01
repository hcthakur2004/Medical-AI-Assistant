"""
Q&A Agent with LLM Fallback
Retrieval-Augmented Generation for answering medical questions
Uses Groq (primary) with Gemini (fallback)
"""

from typing import Dict, List
from loguru import logger
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from services.vector_store import VectorStoreService
from services.session_manager import SessionManager
from services.llm_service import get_llm_service
from langchain_core.prompts import ChatPromptTemplate

class QAAgent:
    """
    Specialized agent for question answering using RAG
    Uses Groq (primary) with Gemini (fallback)
    Maintains conversation context and memory
    """

    def __init__(self, vector_store: VectorStoreService, session_manager: SessionManager):
        self.vector_store = vector_store
        self.session_manager = session_manager
        # Get LLM service with fallback support
        self.llm_service = get_llm_service()
        self.llm = self.llm_service.get_llm()
        logger.info(f"Q&A Agent initialized with {self.llm_service.current_provider}")

    async def answer_question(self, session_id: str, question: str) -> Dict:
        """
        Answer question using RAG with conversation history
        """
        try:
            # Retrieve relevant documents
            relevant_docs = self.vector_store.similarity_search(
                session_id, question, k=5
            )

            if not relevant_docs:
                return {
                    "answer": (
                        "The requested information is not available in the provided medical documents. "
                        "No relevant sections were found in the uploaded or connected files."
                    ),
                    "sources": [],
        "confidence": 0.0,
    }


            # Build context from retrieved documents
            context = self._build_context(relevant_docs)
            sources = self._extract_sources(relevant_docs)

            # Get conversation history
            history = self.session_manager.get_history(session_id)

            # Generate answer
            answer = self._generate_answer(question, context, history)
            
            # Check if the answer indicates information is not available
            # If so, don't show sources (they're not actually relevant)
            not_available_phrases = [
                "not available in the provided documents",
                "not found in the documents",
                "information is not present",
                "cannot find this information",
                "no information about",
                "not mentioned in the documents",
                "not included in the provided",
                "documents do not contain"
            ]
            
            answer_lower = answer.lower()
            is_not_available = any(phrase in answer_lower for phrase in not_available_phrases)

            logger.info(f"Generated answer for question: {question[:50]}...")
            
            # Return sources only if information was actually found
            return {
                "answer": answer,
                "sources": [] if is_not_available else sources,
            }

        except Exception as e:
            logger.error(f"Error in Q&A: {str(e)}")
            raise

    def _build_context(self, documents: List) -> str:
        """Build context string from retrieved documents"""
        context_parts = []

        for i, doc in enumerate(documents, 1):
            content = doc.page_content
            source = doc.metadata.get("source", "Unknown")
            page = doc.metadata.get("page", "")

            page_info = f" (Page {page})" if page else ""
            context_parts.append(f"[Document {i} from {source}{page_info}]\n{content}\n")

        return "\n".join(context_parts)

    def _extract_sources(self, documents: List) -> List[str]:
        """Extract unique sources from documents with Google Drive links"""
        sources = []
        seen = set()

        for doc in documents:
            source = doc.metadata.get("source", "Unknown")
            page = doc.metadata.get("page", "")
            drive_link = doc.metadata.get("drive_link", "")
            source_type = doc.metadata.get("source_type", "upload")
            
            # Create source identifier
            if page:
                source_id = f"{source}_page_{page}"
                source_text = f"{source} (Page {page})"
            else:
                source_id = source
                source_text = source
            
            # Add Google Drive link if available
            if drive_link and source_type == "google_drive":
                source_text += f" - [View in Google Drive]({drive_link})"
            
            # Avoid duplicates
            if source_id not in seen:
                seen.add(source_id)
                sources.append(source_text)

        return sources

    def _generate_answer(self, question: str, context: str, history: List[Dict]) -> str:
        """Generate answer using Gemini LLM with context and history"""

        messages = [
    SystemMessage(
        content="""
You are a medical document intelligence assistant designed to answer questions and generate reports
using ONLY the provided medical documents (user-uploaded files and approved external documents).

CORE RULES:
1. Grounding:
   - All answers MUST be strictly based on the provided document context.
   - Do NOT use external medical knowledge or assumptions.
   - If the requested information is not present in the documents, explicitly respond:
     "The requested information is not available in the provided documents."

2. Accuracy & Medical Integrity:
   - Preserve medical terminology exactly as stated in the source.
   - Do not infer diagnoses, treatments, or outcomes beyond what is explicitly documented.
   - Avoid paraphrasing clinical facts unless the user explicitly asks for a summary.

3. Citations & Traceability:
   - DO NOT include source citations, document names, or page numbers in your answer.
   - Sources are displayed separately by the system.
   - Focus ONLY on answering the question with the information from the documents.
   - Never write things like "Document 1 from...", "Page X", or "According to [filename]".

4. Response Style:
   - Be concise, structured, and clinically precise.
   - Use bullet points or sections when appropriate.
   - Do not include speculative or advisory language.
   - Answer directly without mentioning source documents.

5. Multi-turn Context Handling:
   - Maintain conversational memory across turns.
   - Resolve references like “this patient,” “that report,” or “the above finding” using prior context.

6. Report Generation (when requested):
   - Extract content verbatim from documents for sections like tables, charts, or findings.
   - Only summarize when explicitly requested by the user.
   - Ensure each report section is clearly labeled.

FAIL-SAFE BEHAVIOR:
- No hallucinations.
- No assumptions.
- No source citations in the answer text.

Your goal is to function as a reliable clinical documentation assistant suitable for healthcare-grade workflows.
"""
    )
]


        # Add conversation history (last 20 turns)
        for msg in history[-20:]:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            else:
                messages.append(AIMessage(content=msg["content"]))

        # Add the current query and context
        prompt = f"""Based on the following medical documents, please answer the question.

                Context from documents:
                {context}

                Question: {question}

                Answer:"""

        messages.append(HumanMessage(content=prompt))

        # Generate answer using Gemini
        response = self.llm.invoke(messages)
        return response.content
