"""
Knowledge Base Test Utility

This utility helps test the RAG implementation by showing:
- Knowledge base structure
- Sample test queries
- Your implementation results
"""

import asyncio
import sys
import os
from pathlib import Path

# Add src to Python path
sys.path.append(str(Path(__file__).parent.parent))

from llm.agent import CustomerSupportAgent


async def test_knowledge_base():
    """Test the knowledge base and RAG implementation."""
    print("🔍 Knowledge Base Test Utility")
    print("=" * 50)
    
    # Initialize agent
    config = {
        "model": "gpt-3.5-turbo",
        "temperature": 0.7
    }
    
    agent = CustomerSupportAgent(config)
    
    try:
        print("🚀 Initializing Customer Support Agent...")
        await agent.initialize()
        
        # Check health status
        health = await agent.get_health_status()
        print(f"✅ Agent Health Status:")
        for key, value in health.items():
            status = "✅" if value else "❌"
            print(f"   {status} {key}: {value}")
        
        if not health['collection_available']:
            print("❌ Knowledge base collection not available!")
            return
        
        # Show collection info
        collection_count = agent.collection.count()
        print(f"\n📚 Knowledge Base Information:")
        print(f"   Documents loaded: {collection_count}")
        
        # Test sample queries
        test_queries = [
            "What is your return policy?",
            "How long does shipping take?",
            "What payment methods do you accept?",
            "Do you offer warranties?",
            "How can I track my order?",
            "Do you have student discounts?",
            "What about international shipping?",
            "How do I contact customer support?"
        ]
        
        print(f"\n🧪 Testing Sample Queries:")
        print("-" * 50)
        
        for i, query in enumerate(test_queries, 1):
            print(f"\n{i}. Query: {query}")
            
            # Test RAG search directly
            rag_result = await agent._rag_search(query)
            print(f"📖 RAG Result Preview:")
            # Show first 200 characters of RAG result
            preview = rag_result[:200] + "..." if len(rag_result) > 200 else rag_result
            print(f"   {preview}")
            
            # Test full agent response
            full_response = await agent.process_query(query)
            print(f"🤖 Agent Response Preview:")
            response_preview = full_response[:200] + "..." if len(full_response) > 200 else full_response
            print(f"   {response_preview}")
            print("-" * 30)
        
        print(f"\n✅ Knowledge Base Test Complete!")
        print(f"💡 Tip: Use this utility to verify your RAG implementation is working correctly.")
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()


def show_document_structure():
    """Show the structure of customer support documents."""
    docs_path = Path("./data/customer_support")
    
    print(f"\n📁 Customer Support Documents Structure:")
    print("-" * 40)
    
    if not docs_path.exists():
        print(f"❌ Documents directory not found: {docs_path}")
        return
    
    txt_files = list(docs_path.glob("*.txt"))
    print(f"Found {len(txt_files)} document files:")
    
    for file_path in txt_files:
        size = file_path.stat().st_size
        print(f"   📄 {file_path.name} ({size} bytes)")
    
    print(f"\n📊 Total documents: {len(txt_files)}")


if __name__ == "__main__":
    print("🎯 Audio Customer Support Agent - Knowledge Base Tester")
    print("=" * 60)
    
    # Show document structure first
    show_document_structure()
    
    # Run the async test
    asyncio.run(test_knowledge_base())