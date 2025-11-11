from azure.core.exceptions import ResourceNotFoundError
from azure.search.documents.indexes.models import (
    SearchField,
    SearchFieldDataType,
    VectorSearch,
    HnswAlgorithmConfiguration,
    HnswParameters,
    VectorSearchAlgorithmMetric,
    VectorSearchProfile,
    SearchIndex
)
from backend.azure.azure_client import search_index_client

def create_pdf_chunks_index(index_name: str, embedding_dim: int = 1024):
    """
    Create an Azure Cognitive Search index for PDF chunks with vector search capabilities.
    Args:
        index_name (str): Name of the search index to create.
        embedding_dim (int): Dimension of the embedding vectors.
    """
    try:
        # Check if the index already exists
        search_index_client.get_index(index_name)
        print(f"Index '{index_name}' already exists. Skipping creation.")
        return
    except ResourceNotFoundError:
        print(f"Index '{index_name}' does not exist. Creating it...")

    vector_search = VectorSearch(
        algorithms=[
            HnswAlgorithmConfiguration(
                name="myHnsw",
                parameters=HnswParameters(
                    m=4,
                    ef_construction=400,
                    ef_search=500,
                    metric=VectorSearchAlgorithmMetric.COSINE
                )
            )
        ],
        profiles=[
            VectorSearchProfile(
                name="myHnswProfile",
                algorithm_configuration_name="myHnsw"
            )
        ]
    )

    fields = [
        SearchField(
            name="chunk_id",
            type=SearchFieldDataType.String,
            key=True,
            sortable=True,
            filterable=True,
            facetable=True,
            analyzer_name="keyword"
        ),
        SearchField(
            name="user_id",
            type=SearchFieldDataType.String,
            sortable=True,
            filterable=True,
            facetable=True,
            analyzer_name="keyword"
        ),
        SearchField(
            name="file_name",
            type=SearchFieldDataType.String,
            sortable=True,
            filterable=True,
            facetable=True
        ),
        SearchField(
            name="page_number",
            type=SearchFieldDataType.Int32,
            sortable=True,
            filterable=True,
            facetable=True
        ),
        SearchField(
            name="chunk_index",
            type=SearchFieldDataType.Int32,
            sortable=True,
            filterable=True,
            facetable=True
        ),
        SearchField(
            name="content",
            type=SearchFieldDataType.String,
            sortable=False,
            filterable=False,
            facetable=False,
            analyzer_name="en.microsoft"
        ),
        SearchField(
            name="embedding",
            type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
            searchable=True,
            filterable=False,
            facetable=False,
            sortable=False,
            vector_search_dimensions=embedding_dim,
            vector_search_profile_name="myHnswProfile"
        )
    ]

    index = SearchIndex(
        name=index_name,
        fields=fields,
        vector_search=vector_search
    )

    try:
        search_index_client.create_index(index)
        print(f"Search index '{index_name}' created.")
    except Exception as e:
        print(f"Could not create index '{index_name}': {e}")
