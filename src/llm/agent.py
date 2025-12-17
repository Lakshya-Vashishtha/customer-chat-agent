"""
LLM Agent with RAG (Retrieval-Augmented Generation) for customer support.
"""

import chromadb
import os
import asyncio
from typing import List, Dict, Any, Optional
from pathlib import Path
from chromadb.config import Settings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain.schema import Document
import logging

logger = logging.getLogger(__name__)


class CustomerSupportAgent:
    """
    Customer support agent with RAG capabilities using ChromaDB for knowledge retrieval.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.client = None
        self.collection = None
        self.llm = None
        self.embeddings = None
        self.is_initialized = False
        
        # ChromaDB settings
        self.chroma_path = "./chroma_db"
        self.collection_name = "customer_support_docs"
        
    async def initialize(self) -> None:
        """Initialize the ChromaDB client, embeddings, and LLM."""
        try:
            # Initialize OpenAI components
            api_key = self.config.get("api_key") or os.getenv("OPENAI_API_KEY")
            if not api_key:
                logger.warning("No OpenAI API key found. Using mock responses.")
                self.llm = None
                self.embeddings = None
            else:
                self.embeddings = OpenAIEmbeddings(
                    openai_api_key=api_key,
                    model="text-embedding-ada-002"
                )
                self.llm = ChatOpenAI(
                    openai_api_key=api_key,
                    model=self.config.get("model", "gpt-3.5-turbo"),
                    temperature=self.config.get("temperature", 0.7)
                )
            
            # Initialize ChromaDB
            self.client = chromadb.PersistentClient(
                path=self.chroma_path,
                settings=Settings(anonymized_telemetry=False)
            )
            
            # Get or create collection
            try:
                self.collection = self.client.get_collection(name=self.collection_name)
                logger.info(f"Loaded existing collection: {self.collection_name}")
            except Exception:
                # Collection doesn't exist, create it
                self.collection = self.client.create_collection(
                    name=self.collection_name,
                    metadata={"description": "Customer support documents"}
                )
                logger.info(f"Created new collection: {self.collection_name}")
                
                # Load documents into the collection
                await self._load_documents()
            
            self.is_initialized = True
            logger.info("CustomerSupportAgent initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize CustomerSupportAgent: {e}")
            raise
    
    async def _load_documents(self) -> None:
        """Load customer support documents into ChromaDB."""
        try:
            docs_path = Path("./data/customer_support")
            if not docs_path.exists():
                logger.warning(f"Customer support documents path not found: {docs_path}")
                return
            
            documents = []
            metadatas = []
            ids = []
            
            # Read all text files in the customer support directory
            for file_path in docs_path.glob("*.txt"):
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Split large documents into chunks
                text_splitter = RecursiveCharacterTextSplitter(
                    chunk_size=1000,
                    chunk_overlap=200,
                    length_function=len,
                )
                
                chunks = text_splitter.split_text(content)
                
                for i, chunk in enumerate(chunks):
                    documents.append(chunk)
                    metadatas.append({
                        "title": file_path.stem.replace('_', ' ').title(),
                        "source": str(file_path),
                        "chunk": i
                    })
                    ids.append(f"{file_path.stem}_{i}")
            
            if documents:
                # Add documents to ChromaDB collection
                self.collection.add(
                    documents=documents,
                    metadatas=metadatas,
                    ids=ids
                )
                logger.info(f"Loaded {len(documents)} document chunks into ChromaDB")
            else:
                logger.warning("No documents found to load")
                
        except Exception as e:
            logger.error(f"Failed to load documents: {e}")
            raise
    
    async def _rag_search(self, query: str) -> str:
        """
        Implement ChromaDB query to find relevant documents.
        
        Available resources:
        - self.collection: ChromaDB collection with embedded documents
        - 16 predefined customer support documents already ingested
        
        Implementation steps:
        1. Query ChromaDB for relevant documents
        2. Format results for readability
        3. Return formatted response
        """
        try:
            if not self.collection:
                return "Knowledge base not available."
            
            # Step 1: Query ChromaDB for relevant documents
            results = self.collection.query(
                query_texts=[query],
                n_results=3,
                include=['documents', 'metadatas', 'distances']
            )
            
            # Step 2: Format results for readability
            if not results['documents'] or not results['documents'][0]:
                return "No relevant information found in our knowledge base."
            
            formatted_results = []
            for doc, meta in zip(results['documents'][0], results['metadatas'][0]):
                formatted_results.append(f"**{meta['title']}**\n{doc}")
            
            # Step 3: Return formatted response
            return "\n\n".join(formatted_results)
            
        except Exception as e:
            logger.error(f"RAG search failed: {e}")
            return "Sorry, I encountered an error while searching our knowledge base."
    
    async def process_query(self, query: str) -> str:
        """Process a customer query with RAG and LLM."""
        try:
            if not self.is_initialized:
                return "Agent is not initialized. Please try again later."
            
            # Get relevant context from RAG
            context = await self._rag_search(query)
            
            # If no LLM is available, return RAG results directly
            if not self.llm:
                return f"Based on our knowledge base:\n\n{context}"
            
            # Create prompt with context
            prompt = f"""You are a helpful customer support agent. Use the following context from our knowledge base to answer the customer's question. If the context doesn't contain relevant information, politely say so and offer to connect them with a human agent.

Context from knowledge base:
{context}

Customer question: {query}

Please provide a helpful, friendly response:"""

            # Get LLM response
            response = await self.llm.ainvoke(prompt)
            return response.content
            
        except Exception as e:
            logger.error(f"Failed to process query: {e}")
            return "I apologize, but I'm experiencing technical difficulties. Please contact our customer service team directly for assistance."
    
    async def get_health_status(self) -> Dict[str, Any]:
        """Get health status of the agent."""
        return {
            "initialized": self.is_initialized,
            "collection_available": self.collection is not None,
            "llm_available": self.llm is not None,
            "embeddings_available": self.embeddings is not None
        }


# For testing purposes
async def main():
    """Test the CustomerSupportAgent."""
    config = {
        "model": "gpt-3.5-turbo",
        "temperature": 0.7
    }
    
    agent = CustomerSupportAgent(config)
    await agent.initialize()
    
    # Test queries
    test_queries = [
        "What is your return policy?",
        "How long does shipping take?",
        "Do you offer technical support?",
        "What payment methods do you accept?"
    ]
    
    for query in test_queries:
        print(f"\nQuery: {query}")
        response = await agent.process_query(query)
        print(f"Response: {response}")
        print("-" * 50)


if __name__ == "__main__":
    asyncio.run(main())