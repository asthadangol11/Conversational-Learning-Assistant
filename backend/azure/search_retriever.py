from backend.azure.azure_client import search_client
from azure.search.documents.models import VectorizedQuery

class SearchRetriever:
    def __init__(self, user_id: str, client=search_client):
        self.client = client
        self.user_id = user_id

    def get_chunks_by_file(self, file_name: str, top: int = 50):
        """
        Retrieve all chunks for a given file_name from Azure Cognitive Search.
        """
        results = self.client.search(
            search_text="*",
            filter=f"file_name eq '{file_name}' and user_id eq '{self.user_id}'",
            top=top
        )
        chunks = []
        for result in results:
            chunks.append({
                "chunk_id": result["chunk_id"],
                "user_id": result["user_id"],
                "file_name": result["file_name"],
                "page_number": result["page_number"],
                "chunk_index": result["chunk_index"],
                "content": result["content"],
                "embedding": result.get("embedding", None)
            })
        return chunks

    def delete_chunks_by_file(self, file_name: str) -> int:
        """
        Delete all chunks in the index that belong to the given file_name.
        Returns the number of deleted chunks.
        """
        chunks = self.get_chunks_by_file(file_name, top=1000)
        if not chunks:
            return 0

        keys_to_delete = [{"chunk_id": c["chunk_id"]} for c in chunks]

        self.client.delete_documents(documents=keys_to_delete)
        return len(keys_to_delete)
    
    def get_all_file_names(self):
        """
        Return a list of distinct file names from the search index.
        """
        results = self.client.search(
            search_text="*",
            select="file_name",
            filter=f"user_id eq '{self.user_id}'",
            top=1000
        )
        file_names = {doc["file_name"] for doc in results if "file_name" in doc}
        return sorted(file_names)
    
    def search_similar_chunks(self, query_embedding: list, top_k: int = 5):
        """
        Retrieve the top_k most relevant chunks using a vector search.
        
        Args:
            query_embedding (list): Embedding vector for the query.
            top_k (int): Number of top results to return.
        
        Returns:
            List[dict]: List of chunks with metadata and content.
        """
        results = self.client.search(
            search_text="",
            vector_queries=[
                VectorizedQuery(
                    vector=query_embedding,
                    fields="embedding",
                    k_nearest_neighbors=top_k,
                    exhaustive=True
                )
            ],
            select=["chunk_id", "user_id", "file_name", "page_number", "chunk_index", "content", "embedding"],
            top=top_k,
            include_total_count=True,
            filter=f"user_id eq '{self.user_id}'"
        )

        chunks = []
        for r in results:
            chunks.append({
                "chunk_id": r["chunk_id"],
                "user_id": r["user_id"],
                "file_name": r["file_name"],
                "page_number": r["page_number"],
                "chunk_index": r["chunk_index"],
                "content": r["content"],
                "embedding": r.get("embedding")
            })
        return chunks
