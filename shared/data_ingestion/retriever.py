"""LangChain-compatible retriever for Gemini File Search Store.

This module provides a LangChain retriever that uses Gemini File Search
for RAG applications, plus utilities for creating RAG chains.
"""

import os
from typing import Any

from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

from google import genai
from google.genai import types

import structlog

logger = structlog.get_logger(__name__)


class GeminiFileSearchRetriever(BaseRetriever):
    """LangChain retriever using Gemini File Search Store.

    This retriever uses Google's Gemini File Search API for semantic
    document retrieval, which provides:
    - Automatic chunking and embedding
    - Semantic search with citations
    - Metadata filtering
    - Grounding information

    Example:
        retriever = GeminiFileSearchRetriever(
            store_name="fileSearchStores/abc123",
            api_key="your-api-key",
        )

        docs = retriever.invoke("What is machine learning?")
        for doc in docs:
            print(doc.page_content)
            print(doc.metadata)
    """

    store_name: str
    """Full store name (e.g., 'fileSearchStores/abc123')"""

    api_key: str | None = None
    """Gemini API key (uses GEMINI_API_KEY env var if not provided)"""

    model: str = "gemini-2.5-flash"
    """Model to use for retrieval"""

    k: int = 5
    """Number of documents to retrieve"""

    metadata_filter: str | None = None
    """Filter expression (e.g., 'author=John')"""

    include_grounding: bool = True
    """Include grounding metadata in document metadata"""

    class Config:
        arbitrary_types_allowed = True

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.api_key:
            self.api_key = os.environ.get("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("Gemini API key required. Set GEMINI_API_KEY or pass api_key.")

        # Normalize store name
        if not self.store_name.startswith("fileSearchStores/"):
            self.store_name = f"fileSearchStores/{self.store_name}"

    def _get_client(self) -> genai.Client:
        """Get Gemini client."""
        return genai.Client(api_key=self.api_key)

    def _get_relevant_documents(
        self,
        query: str,
        *,
        run_manager: CallbackManagerForRetrieverRun,
    ) -> list[Document]:
        """Retrieve relevant documents using Gemini File Search.

        Args:
            query: Search query
            run_manager: Callback manager

        Returns:
            List of relevant documents
        """
        client = self._get_client()

        # Build file search configuration
        file_search_config = types.FileSearch(
            file_search_store_names=[self.store_name],
        )

        if self.metadata_filter:
            file_search_config = types.FileSearch(
                file_search_store_names=[self.store_name],
                metadata_filter=self.metadata_filter,
            )

        # Create a retrieval-focused prompt
        retrieval_prompt = f"""Based on the documents in the knowledge base, find the most relevant information for this query:

Query: {query}

Provide a detailed response with specific quotes and references from the source documents."""

        try:
            response = client.models.generate_content(
                model=self.model,
                contents=retrieval_prompt,
                config=types.GenerateContentConfig(
                    tools=[types.Tool(file_search=file_search_config)],
                ),
            )

            documents = []

            # Extract the main response as a document
            if hasattr(response, "text") and response.text:
                main_doc = Document(
                    page_content=response.text,
                    metadata={
                        "source": "gemini_file_search",
                        "store_name": self.store_name,
                        "query": query,
                    },
                )

                # Add grounding metadata if available
                if self.include_grounding and hasattr(response, "candidates"):
                    for candidate in response.candidates:
                        if hasattr(candidate, "grounding_metadata"):
                            grounding = candidate.grounding_metadata

                            # Extract grounding chunks if available
                            if hasattr(grounding, "grounding_chunks"):
                                for i, chunk in enumerate(grounding.grounding_chunks):
                                    chunk_doc = Document(
                                        page_content=getattr(chunk, "text", str(chunk)),
                                        metadata={
                                            "source": "grounding_chunk",
                                            "chunk_index": i,
                                            "store_name": self.store_name,
                                        },
                                    )
                                    documents.append(chunk_doc)

                            # Add grounding support info to main doc
                            if hasattr(grounding, "grounding_supports"):
                                main_doc.metadata["grounding_supports"] = [
                                    str(s) for s in grounding.grounding_supports
                                ]

                documents.insert(0, main_doc)

            logger.info(
                "retrieval_complete",
                query_preview=query[:100],
                documents_found=len(documents),
            )

            return documents[:self.k]

        except Exception as e:
            logger.error("retrieval_failed", query=query, error=str(e))
            return []


def create_rag_chain(
    retriever: GeminiFileSearchRetriever,
    llm: BaseChatModel,
    system_prompt: str | None = None,
) -> Any:
    """Create a RAG chain using the Gemini File Search retriever.

    Args:
        retriever: GeminiFileSearchRetriever instance
        llm: LangChain chat model for generation
        system_prompt: Custom system prompt

    Returns:
        LCEL chain for RAG

    Example:
        from langchain.chat_models import init_chat_model

        retriever = GeminiFileSearchRetriever(store_name="my-store")
        llm = init_chat_model("gemini-2.0-flash", model_provider="google_vertexai")

        chain = create_rag_chain(retriever, llm)
        response = chain.invoke("What is the main topic?")
    """
    default_system = """You are a helpful assistant that answers questions based on the provided context.

Use the following context to answer the question. If the context doesn't contain relevant information, say so.

Context:
{context}"""

    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt or default_system),
        ("human", "{question}"),
    ])

    def format_docs(docs: list[Document]) -> str:
        """Format retrieved documents for the prompt."""
        formatted = []
        for i, doc in enumerate(docs, 1):
            source = doc.metadata.get("source", "unknown")
            formatted.append(f"[{i}] ({source})\n{doc.page_content}")
        return "\n\n".join(formatted)

    chain = (
        {
            "context": retriever | format_docs,
            "question": RunnablePassthrough(),
        }
        | prompt
        | llm
        | StrOutputParser()
    )

    return chain


def create_conversational_rag_chain(
    retriever: GeminiFileSearchRetriever,
    llm: BaseChatModel,
    memory_key: str = "chat_history",
) -> Any:
    """Create a conversational RAG chain with memory.

    Args:
        retriever: GeminiFileSearchRetriever instance
        llm: LangChain chat model
        memory_key: Key for chat history in the input

    Returns:
        Conversational RAG chain
    """
    from langchain_core.messages import AIMessage, HumanMessage

    system_prompt = """You are a helpful assistant that answers questions based on the provided context and conversation history.

Use the following context to answer the question. If the context doesn't contain relevant information, acknowledge this and provide what help you can.

Context:
{context}

Conversation History:
{chat_history}"""

    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human", "{question}"),
    ])

    def format_docs(docs: list[Document]) -> str:
        formatted = []
        for i, doc in enumerate(docs, 1):
            formatted.append(f"[{i}] {doc.page_content}")
        return "\n\n".join(formatted)

    def format_history(history: list) -> str:
        if not history:
            return "No previous conversation."
        formatted = []
        for msg in history:
            if isinstance(msg, HumanMessage):
                formatted.append(f"Human: {msg.content}")
            elif isinstance(msg, AIMessage):
                formatted.append(f"Assistant: {msg.content}")
        return "\n".join(formatted)

    chain = (
        {
            "context": lambda x: format_docs(retriever.invoke(x["question"])),
            "question": lambda x: x["question"],
            "chat_history": lambda x: format_history(x.get(memory_key, [])),
        }
        | prompt
        | llm
        | StrOutputParser()
    )

    return chain
