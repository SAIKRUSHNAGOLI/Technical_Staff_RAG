"""FAQ Search Service - RAG-based question answering"""

import logging
import time
from typing import List, Dict, Any, AsyncGenerator

from app.api.infra.adapters.azure_openai_adapter import AzureOpenAIAdapter
from app.api.infra.adapters.azure_ai_search_adapter import AzureAISearchAdapter
from app.core.config import settings


def get_faq_search_service() -> "FAQSearchService":
    """Dependency injection for FAQ search service"""
    openai_adapter = AzureOpenAIAdapter(
        api_key=settings.AZURE_OPENAI_API_KEY,
        api_version=settings.AZURE_OPENAI_API_VERSION,
        azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
        deployment_name=settings.AZURE_OPENAI_DEPLOYMENT_NAME,
        embedding_deployment_name=settings.AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME,
    )
    
    search_adapter = AzureAISearchAdapter(
        endpoint=settings.AZURE_SEARCH_ENDPOINT,
        api_key=settings.AZURE_SEARCH_API_KEY,
        index_name=settings.AZURE_SEARCH_INDEX_NAME or "qa-knowledge-base-v3",
        vector_field_name="questionVector",
    )
    
    return FAQSearchService(
        openai_adapter=openai_adapter,
        search_adapter=search_adapter,
    )


class FAQSearchService:
    """FAQ検索サービス - RAGベースの質問応答"""

    def __init__(
        self,
        openai_adapter: AzureOpenAIAdapter,
        search_adapter: AzureAISearchAdapter,
        embedding_model: str = "text-embedding-3-large",
        chat_model: str = "gpt-4o",
    ):
        self._openai_adapter = openai_adapter
        self._search_adapter = search_adapter
        self._embedding_model = embedding_model
        self._chat_model = chat_model
        self._logger = logging.getLogger(self.__class__.__name__)

    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding using Azure OpenAI"""
        start_time = time.time()
        self._logger.info("Generating embedding...")
        embedding = await self._openai_adapter.create_embedding(text=text)
        elapsed_time = time.time() - start_time
        self._logger.info(f"Embedding generation completed in {elapsed_time:.3f}s")
        return embedding

    async def search_similar_qas(
        self, 
        embedding: List[float], 
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Search Azure AI Search for similar QAs using vector search"""
        start_time = time.time()
        self._logger.info(f"Searching top {top_k} similar QAs...")
        
        results = await self._search_adapter.vector_search(
            query_vector=embedding,
            top=top_k,
            select=["question", "answer", "category", "source"]
        )
        
        results_list = [
            {
                "question": result.get("question"),
                "answer": result.get("answer"),
                "score": result.get("@search.score", 0.0)
            }
            for result in results
        ]
        
        elapsed_time = time.time() - start_time
        self._logger.info(f"Found {len(results_list)} similar QAs in {elapsed_time:.3f}s")
        return results_list

    async def generate_answer_stream(
        self, 
        question: str, 
        context_qas: List[Dict[str, Any]]
    ) -> AsyncGenerator[str, None]:
        
        """Generating answer using Azure OpenAI with streaming"""

        start_time = time.time()
        self._logger.info("Generating answer with streaming...")
        
        # Build context from top QAs
        context = "\n\n".join([
            f"Q: {qa['question']}\nA: {qa['answer']}"
            for qa in context_qas[:5]
        ])
        
        system_prompt = """You are a knowledge base assistant. Follow these rules strictly:
1. ONLY answer if the question is directly related to the provided knowledge base entries
2. If the knowledge base entries are about completely different topics than the question, respond ONLY with: "I couldn't find relevant information in the knowledge base to answer your question."
3. For relevant topics in the knowledge base: provide a DETAILED, comprehensive, and well-explained answer
4. Expand on the information with clear explanations, context, and examples where applicable
5. Break down complex concepts into simple, easy-to-understand language
6. Aim for thorough responses (at least 4-6 sentences) that fully address the question
7. Rephrase and improve the knowledge base content for clarity and correctness
8. Do NOT add information not in the knowledge base
9. Do NOT mention other unrelated topics from the knowledge base
10. Do NOT make suggestions or ask follow-up questions"""
        
        user_prompt = f"""Knowledge Base:
{context}

Question: {question}

Answer:"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        # Stream response
        first_chunk = True
        async for chunk in self._openai_adapter.stream(
            messages=messages,
            temperature=0.7
        ):
            if chunk.choices and len(chunk.choices) > 0:
                if chunk.choices[0].delta.content:
                    if first_chunk:
                        first_token_time = time.time() - start_time
                        self._logger.info(f"First token received in {first_token_time:.3f}s")
                        first_chunk = False
                    yield chunk.choices[0].delta.content
        
        total_time = time.time() - start_time
        self._logger.info(f"Answer streaming completed in {total_time:.3f}s")

    async def search_and_answer(
        self, 
        question: str, 
        top_k: int = 5,
        min_score: float = 0.60
    ) -> AsyncGenerator[str, None]:
        """
        Main method: Search FAQ and generate answer with streaming
        
        Args:
            question: User's question
            top_k: Number of similar QAs to retrieve
            min_score: Minimum relevance score threshold (0.0-1.0)
            
        Yields:
            Answer chunks
        """
        self._logger.info(f"FAQ search started: {question[:50]}...")
        total_start_time = time.time()
        
        # Step 1: Generate embedding
        embedding = await self.generate_embedding(question)
        
        # Step 2: Search similar QAs
        similar_qas = await self.search_similar_qas(embedding, top_k)
        
        # Step 3: Check relevance
        if not similar_qas:
            self._logger.warning("No similar QAs found")
            yield "I couldn't find relevant information in the knowledge base to answer your question."
            return
        
        # Filter by minimum score
        relevant_qas = [qa for qa in similar_qas if qa['score'] >= min_score]
        
        if not relevant_qas:
            self._logger.warning(f"No QAs above relevance threshold {min_score}. Top score: {similar_qas[0]['score']:.3f}")
            yield "I couldn't find relevant information in the knowledge base to answer your question."
            return
        
        self._logger.info(f"Found {len(relevant_qas)} relevant QAs (score >= {min_score})")
        
        # Step 4: Generate and stream answer
        async for chunk in self.generate_answer_stream(question, relevant_qas):
            yield chunk
        
        total_time = time.time() - total_start_time
        self._logger.info(f"FAQ search completed in {total_time:.3f}s (total)")
