"""
Orchestrator Agent - Central Controller
Routes requests to specialized agents and manages workflow
"""

from typing import List, Dict
from loguru import logger
from langchain_google_genai import ChatGoogleGenerativeAI  
from langchain_core.prompts import ChatPromptTemplate
from agents.document_processor import DocumentLoaderAgent
from agents.qa_agent import QAAgent
from agents.data_extraction_agent import ExtractionAgent
from agents.report_generator import ReportAssemblyAgent
from agents.summary_generator import SummarizationAgent
from services.vector_store import VectorStoreService
from services.session_manager import SessionManager
# import google.generativeai as genai


class OrchestratorAgent:
    """
    Central orchestrator that coordinates all specialized agents
    Decides which agent to invoke based on user intent
    """
    
    def __init__(self, vector_store: VectorStoreService, session_manager: SessionManager):
        self.vector_store = vector_store
        self.session_manager = session_manager
        
        # Initialize specialized agents
        self.doc_loader = DocumentLoaderAgent(vector_store)
        self.qa_agent = QAAgent(vector_store, session_manager)
        self.extraction_agent = ExtractionAgent()
        self.report_agent = ReportAssemblyAgent()
        self.summarization_agent = SummarizationAgent()
        
        # Get LLM with fallback support
        from services.llm_service import get_llm_service
        self.llm_service = get_llm_service()
        self.llm = self.llm_service.get_llm()
        
        logger.info(f"Orchestrator initialized with {self.llm_service.current_provider} and all agents")
    
    async def process_documents(
        self, 
        session_id: str, 
        file_paths: List[str], 
        include_drive: bool = True,
        drive_file_ids: List[str] = None
    ) -> str:
        """
        Process uploaded documents through Document Loader Agent
        
        Args:
            session_id: Session identifier
            file_paths: List of local file paths to process
            include_drive: Whether to include Google Drive files
            drive_file_ids: Optional list of specific Drive file IDs to load
        """
        try:
            logger.info(f"Processing {len(file_paths)} uploaded documents for session {session_id}")
            
            # Delegate document loading to DocumentLoaderAgent
            # This handles file type detection, parsing (PDF/DOCX/Images), and vector embedding
            result = await self.doc_loader.load_and_process(
                session_id, 
                file_paths, 
                include_drive=include_drive,
                drive_file_ids=drive_file_ids
            )
            
            # Extract Drive file paths if any were processed
            # The document processor now returns drive_file_paths in the result
            drive_file_paths = result.get("drive_file_paths", []) if isinstance(result, dict) else []
            
            # Store session metadata (file paths) for later use in RAG and Reporting
            # We store both local uploaded files and temporary paths for Drive files
            self.session_manager.create_session(session_id, file_paths, drive_file_paths)
            
            logger.info(f"Documents processed successfully for session {session_id}")
            return result
            
        except Exception as e:
            logger.error(f"Error in document processing: {str(e)}")
            raise
    
    async def process_query(self, session_id: str, query: str) -> Dict:
        """Process user query through appropriate agent"""
        try:
            logger.info(f"Processing query for session {session_id}: {query}")
            
            # 1. Intent Classification: Decide if this is a general Q&A or specific extraction
            # Uses Gemini Flash to categorize query into 'qa', 'extraction', or 'report'
            intent = self._classify_intent(query)
            logger.info(f"Classified intent: {intent}")
            
            # 2. Agent Routing: Dispatch to specific agent based on intent
            if intent == "qa":
                # General Q&A: Uses RAG (Retrieve-Augmented Generation) to answer from context
                response = await self.qa_agent.answer_question(session_id, query)
            elif intent == "extraction":
                # Structured Extraction: Extracts specific data/tables without chatty context
                response = await self._handle_extraction(session_id, query)
            else:
                # Default fallback is Q&A
                response = await self.qa_agent.answer_question(session_id, query)
            
            # 3. Memory Management: Persist interaction to session history
            # This allows future queries to reference previous context
            self.session_manager.add_to_history(session_id, "user", query)
            self.session_manager.add_to_history(session_id, "assistant", response["answer"])
            
            return response
            
        except Exception as e:
            logger.error(f"Error processing query: {str(e)}")
            raise
    
    async def generate_report(self, session_id: str, sections: List[str]) -> str:
        """Generate structured report"""
        try:
            logger.info(f"Generating report for session {session_id}")
            
            # Retrieve all files associated with this session (Local + Drive)
            session_data = self.session_manager.get_session(session_id)
            uploaded_files = session_data.get("file_paths", [])
            drive_files = session_data.get("drive_file_paths", [])
            
            # Combine all paths to ensure report covers ALL documents
            all_file_paths = uploaded_files + drive_files
            
            # 1. Content Extraction Phase
            # Iterate through requested sections (e.g., "Patient History", "Blood Work")
            # and extract relevant content for each section using the ExtractionAgent
            extracted_content = {}
            for section in sections:
                if section == "Summary":
                    # Special handling for Summary: Uses vector store to generate broad overview
                    summary = await self.summarization_agent.generate_summary(session_id, self.vector_store)
                    extracted_content[section] = summary
                else:
                    # Specific section extraction from raw files (uses LLM to parse docs)
                    content = await self.extraction_agent.extract_for_section(all_file_paths, section)
                    extracted_content[section] = content
            
            # 2. Report Assembly Phase
            # Compile extracted content into a styled PDF using ReportAssemblyAgent
            report_path = await self.report_agent.assemble_report(session_id, extracted_content, sections)
            
            logger.info(f"Report generated successfully: {report_path}")
            return report_path
            
        except Exception as e:
            logger.error(f"Error generating report: {str(e)}")
            raise
    
    def _classify_intent(self, query: str) -> str:
        """Classify user intent using Gemini Flash-2.5"""
        prompt = ChatPromptTemplate.from_template(
            """Classify the following query into one of these categories:
            - qa: General question answering about the documents
            - extraction: Specific request to extract tables, data, or images
            - report: Request to generate a report
            
            Query: {query}
            
            Respond with only the category name."""
        )
        
        try:
            messages = prompt.format_messages(query=query)
            response = self.llm.invoke(messages)
            intent = response.content.strip().lower()
            
            if intent not in ["qa", "extraction", "report"]:
                intent = "qa"
            return intent
            
        except Exception as e:
            logger.warning(f"Error classifying intent, defaulting to qa: {str(e)}")
            return "qa"
    
    async def _handle_extraction(self, session_id: str, query: str) -> Dict:
        """Handle extraction requests"""
        session_data = self.session_manager.get_session(session_id)
        # Combine uploaded and drive files for extraction
        uploaded_files = session_data.get("file_paths", [])
        drive_files = session_data.get("drive_file_paths", [])
        all_file_paths = uploaded_files + drive_files
        
        # Route logic to ExtractionAgent
        extracted = await self.extraction_agent.extract_from_query(all_file_paths, query)
        
        return {
            "answer": extracted.get("content", "No data found."),
            "sources": extracted.get("sources", [])
        }
