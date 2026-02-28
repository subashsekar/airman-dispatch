"""RAG Engine service for rule retrieval and citation."""

import re
import ollama
import chromadb
from pathlib import Path
from typing import List, Dict, Optional, Any
from dataclasses import dataclass

from src.config import get_settings
from src.schemas import RuleCitation

settings = get_settings()


@dataclass
class DocumentChunk:
    """Represents a chunk of a document."""
    id: str
    content: str
    source: str
    section: str


class RAGEngine:
    """RAG Engine for retrieving and citing rules."""
    
    def __init__(self):
        self.ollama_client = ollama.AsyncClient(host=settings.ollama_url)
        self.embedding_model = settings.embedding_model
        self.llm_model = settings.ollama_model
        
        # Initialize ChromaDB with retry
        import time
        from urllib.parse import urlparse
        
        # Parse the ChromaDB URL from settings
        parsed_url = urlparse(settings.chroma_url)
        host = parsed_url.hostname or "chroma"
        port = parsed_url.port or 8000
        
        max_retries = 5
        for i in range(max_retries):
            try:
                # Connect to ChromaDB with proper settings to handle tenants
                # Use the correct API for newer versions of ChromaDB
                self.chroma_client = chromadb.HttpClient(
                    host=host, 
                    port=port, 
                    settings=chromadb.Settings(
                        anonymized_telemetry=False,
                        is_persistent=True
                    )
                )
                # Test connection
                self.chroma_client.heartbeat()
                break
            except Exception as e:
                if i == max_retries - 1:
                    print(f"Warning: Could not connect to ChromaDB after {max_retries} attempts: {e}")
                    # Make ChromaDB optional - don't crash if unavailable
                    self.chroma_client = None
                else:
                    time.sleep(2 ** i)  # Exponential backoff
        
        self.collection_name = "rules"
        self._collection = None
    
    @property
    def collection(self):
        """Get or create the rules collection."""
        if self._collection is None:
            if self.chroma_client is None:
                # If ChromaDB is still not available, return None or handle gracefully
                print("Warning: ChromaDB is not available, RAG functionality will be limited.")
                return None
            try:
                self._collection = self.chroma_client.get_collection(self.collection_name)
            except Exception:
                self._collection = self.chroma_client.create_collection(
                    name=self.collection_name,
                    metadata={"hnsw:space": "cosine"}
                )
        return self._collection
    
    def _chunk_markdown(self, content: str, source: str, chunk_size: int = 500) -> List[DocumentChunk]:
        """Split markdown content into chunks."""
        chunks = []
        
        # Split by headers
        sections = re.split(r'\n(?=#{1,3}\s)', content)
        
        chunk_id = 0
        for section in sections:
            if not section.strip():
                continue
            
            # Extract section title
            lines = section.strip().split('\n')
            section_title = lines[0].strip('#').strip() if lines else "General"
            
            # Further split if section is too long
            section_content = '\n'.join(lines)
            if len(section_content) > chunk_size:
                # Split by paragraphs
                paragraphs = section_content.split('\n\n')
                current_chunk = ""
                
                for para in paragraphs:
                    if len(current_chunk) + len(para) > chunk_size and current_chunk:
                        chunks.append(DocumentChunk(
                            id=f"{source}#chunk{chunk_id}",
                            content=current_chunk.strip(),
                            source=source,
                            section=section_title
                        ))
                        chunk_id += 1
                        current_chunk = para
                    else:
                        current_chunk += "\n\n" + para if current_chunk else para
                
                if current_chunk.strip():
                    chunks.append(DocumentChunk(
                        id=f"{source}#chunk{chunk_id}",
                        content=current_chunk.strip(),
                        source=source,
                        section=section_title
                    ))
                    chunk_id += 1
            else:
                chunks.append(DocumentChunk(
                    id=f"{source}#chunk{chunk_id}",
                    content=section_content,
                    source=source,
                    section=section_title
                ))
                chunk_id += 1
        
        return chunks
    
    async def ingest_rules(self, bucket_path: Path) -> int:
        """
        Ingest rule documents from bucket into vector store.
        
        Returns:
            Number of chunks ingested
        """
        # Load markdown files
        rules_files = [
            ("weather_minima.md", "weather_minima"),
            ("dispatch_rules.md", "dispatch_rules")
        ]
        
        all_chunks = []
        for filename, source in rules_files:
            file_path = bucket_path / filename
            if file_path.exists():
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
                chunks = self._chunk_markdown(content, source)
                all_chunks.extend(chunks)
        
        # Generate embeddings and store in ChromaDB
        if self.collection is None:
            print("Warning: ChromaDB collection is not available, skipping ingestion.")
            return 0
            
        for chunk in all_chunks:
            try:
                # Generate embedding
                embedding_response = await self.ollama_client.embeddings(
                    model=self.embedding_model,
                    prompt=chunk.content
                )
                embedding = embedding_response["embedding"]
                
                # Add to collection
                self.collection.add(
                    ids=[chunk.id],
                    embeddings=[embedding],
                    documents=[chunk.content],
                    metadatas=[{
                        "source": chunk.source,
                        "section": chunk.section
                    }]
                )
            except Exception as e:
                print(f"Error ingesting chunk {chunk.id}: {e}")
                continue
        
        return len(all_chunks)
    
    async def query_rules(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None,
        n_results: int = 3
    ) -> List[RuleCitation]:
        """
        Query rules and return relevant citations.
        
        Args:
            query: Search query
            context: Additional context (stage, sortie_type, etc.)
            n_results: Number of results to return
            
        Returns:
            List of RuleCitation objects
        """
        # Enhance query with context
        enhanced_query = query
        if context:
            stage = context.get("stage", "")
            sortie_type = context.get("sortie_type", "")
            if stage or sortie_type:
                enhanced_query = f"{query} for {stage} stage {sortie_type}"
        
        if self.collection is None:
            print("Warning: ChromaDB collection is not available, returning empty results.")
            return []
            
        try:
            # Generate query embedding
            query_embedding_response = await self.ollama_client.embeddings(
                model=self.embedding_model,
                prompt=enhanced_query
            )
            query_embedding = query_embedding_response["embedding"]
            
            # Query ChromaDB
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                include=["documents", "metadatas", "distances"]
            )
            
            citations = []
            if results and results["ids"]:
                for i, doc_id in enumerate(results["ids"][0]):
                    doc = results["documents"][0][i]
                    meta = results["metadatas"][0][i]
                    distance = results["distances"][0][i]
                    
                    # Convert distance to relevance score (cosine distance to similarity)
                    relevance = 1.0 - min(distance, 1.0)
                    
                    citations.append(RuleCitation(
                        chunk_id=doc_id,
                        content=doc,
                        source=meta.get("source", "unknown"),
                        relevance_score=relevance
                    ))
            
            return citations
            
        except Exception as e:
            print(f"Error querying rules: {e}")
            return []
    
    async def get_weather_minima(
        self,
        stage: str,
        sortie_type: str
    ) -> Dict[str, Any]:
        """
        Get weather minima for a specific stage and sortie type.
        
        Returns:
            Dict with ceiling, visibility, wind requirements
        """
        query = f"weather minima requirements for {stage} {sortie_type}"
        citations = await self.query_rules(
            query,
            context={"stage": stage, "sortie_type": sortie_type}
        )
        
        # Parse minima from citations
        minima = {
            "ceiling": None,
            "visibility": None,
            "wind": None,
            "citations": []
        }
        
        for citation in citations:
            minima["citations"].append(citation.chunk_id)
            
            # Extract values using simple regex
            content = citation.content.lower()
            
            # Ceiling
            ceiling_match = re.search(r'ceiling[:\s]+(\d+)\s*feet', content)
            if ceiling_match and minima["ceiling"] is None:
                minima["ceiling"] = int(ceiling_match.group(1))
            
            # Visibility
            vis_match = re.search(r'visibility[:\s]+(\d+)\s*kilometers', content)
            if vis_match and minima["visibility"] is None:
                minima["visibility"] = float(vis_match.group(1))
            
            # Wind
            wind_match = re.search(r'wind[:\s]+maximum\s+(\d+)\s*knots', content)
            if wind_match and minima["wind"] is None:
                minima["wind"] = int(wind_match.group(1))
        
        # Default minima if not found
        if minima["ceiling"] is None:
            minima["ceiling"] = 1500  # Default ceiling
        if minima["visibility"] is None:
            minima["visibility"] = 5.0  # Default visibility
        if minima["wind"] is None:
            minima["wind"] = 20  # Default wind
        
        return minima
    
    async def check_sim_substitution_eligible(
        self,
        sortie_type: str
    ) -> tuple[bool, List[str]]:
        """
        Check if a sortie type is eligible for simulator substitution.
        
        Returns:
            Tuple of (is_eligible, citations)
        """
        query = f"simulator substitution rules for {sortie_type}"
        citations = await self.query_rules(query, n_results=2)
        
        eligible_types = [
            "instrument", "procedures", "emergency", 
            "checkride prep", "systems training"
        ]
        
        is_eligible = any(
            t in sortie_type.lower() for t in eligible_types
        )
        
        citation_ids = [c.chunk_id for c in citations]
        
        return is_eligible, citation_ids
