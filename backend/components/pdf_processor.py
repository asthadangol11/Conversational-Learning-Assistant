import io
import os
import uuid
import re
from PyPDF2 import PdfReader, PdfWriter
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import AnalyzeDocumentRequest, DocumentContentFormat
from langchain.text_splitter import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from backend.azure.azure_client import search_client
from backend.models.embedding_client import embedding_model
from backend.components.markdown_helper import normalize_pagebreak_comments, normalize

class PDFProcessor:
    def __init__(self, client: DocumentIntelligenceClient, user_id: str, page_split_number: int = 2, output_dir: str = "output"):
        self.client = client
        self.user_id = user_id
        self.page_split_number = page_split_number
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

        # Markdown chunking setup
        self.headers_to_split_on = [
            ("#", "Header 1"),
            ("##", "Header 2"),
            ("###", "Header 3"),
        ]
        self.markdown_splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=self.headers_to_split_on,
            strip_headers=False,
        )

        self.chunk_size = 2000
        self.chunk_overlap = 100
        self.recursive_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap
        )

        self.embedding_model = embedding_model

    def _split_pdf_into_pages(self, pdf_file):
        """
        Split a PDF into chunks of 2 pages, return list of bytes.
        Splitting is necessary because free Azure tier only allows 2 pages per request.
        """
        reader = PdfReader(pdf_file)
        page_chunks = []

        for i in range(0, len(reader.pages), self.page_split_number):
            writer = PdfWriter()
            start_page = i + 1
            end_page = min(i + self.page_split_number, len(reader.pages))
            for j in range(i, end_page):
                writer.add_page(reader.pages[j])

            buffer = io.BytesIO()
            writer.write(buffer)
            buffer.seek(0)
            page_chunks.append({
                "bytes": buffer.read(),
                "start_page": start_page,
                "end_page": end_page
            })

        return page_chunks

    def _page_chunk_to_markdown(self, pdf_chunk: dict) -> str:
        """Send one chunk (2 pages) to Azure and return Markdown text."""
        poller = self.client.begin_analyze_document(
            model_id="prebuilt-layout",
            body=AnalyzeDocumentRequest(bytes_source=pdf_chunk["bytes"]),
            output_content_format=DocumentContentFormat.MARKDOWN,
        )
        result = poller.result()

        return {
            "markdown": result.content,
            "start_page": pdf_chunk["start_page"],
            "end_page": pdf_chunk["end_page"]
        }

    def pdf_to_markdown(self, pdf_file, filename: str, save_output_file: bool = False) -> str:
        """
        Transform a PDF file to combined Markdown text by splitting it into 2-page chunks,
        tranforming the chunks to Markdown and combining them back to one file afterwards
        Inserts <!-- PageBreak: filename=... --> markers between chunks.
        """
        page_chunks = self._split_pdf_into_pages(pdf_file)
        markdown_parts = []

        for pdf_chunk in page_chunks:
            md_chunk = self._page_chunk_to_markdown(pdf_chunk)
            # add PageBreak marker with filename (can be used later for metadata)
            md_with_marker = (
                f"{md_chunk['markdown']}\n\n"
                f"<!-- PageBreak: filename={filename}, pages={md_chunk['start_page']}-{md_chunk['end_page']} -->\n\n"
            )
            markdown_parts.append(md_with_marker)

        combined_md = "".join(markdown_parts)
        combined_md = normalize_pagebreak_comments(combined_md)

        if save_output_file:
            combined_output_path = os.path.join(self.output_dir, f"{os.path.splitext(filename)[0]}_combined.md")
            with open(combined_output_path, "w", encoding="utf-8") as f:
                f.write(combined_md)
            print(f"Combined Markdown saved to {combined_output_path}")

        return combined_md
    
    def chunk_markdown(self, markdown_text: str, filename: str):
        """
        Split Markdown text hierarchically: header-based, then recursive character splitting.
        Assigns page metadata (filename, page number) based on PageBreak comments found in chunks.
        Works backwards through chunks so that metadata is inherited until the next PageBreak.
        
        Returns a list of dicts containing:
        - 'chunk_index'
        - 'markdown'
        - 'filename'
        - 'page_number'
        """
        markdown_text = normalize(markdown_text)
        header_splits = self.markdown_splitter.split_text(markdown_text)
        all_chunks = []
        chunk_counter = 0

        raw_chunks = []
        for split in header_splits:
            recursive_chunks = self.recursive_splitter.split_text(split.page_content)
            for r_chunk in recursive_chunks:
                raw_chunks.append(r_chunk)

        # regex to find metadata in PageBreak comment
        pagebreak_pattern = re.compile(
            r"<!--\s*PageBreak:\s*filename=([^,>]+),\s*pages=(\d+)(?:-\d+)?\s*-->", re.IGNORECASE
        )

        current_file = filename
        current_page = None

        # process chunks in reverse order
        for r_chunk in reversed(raw_chunks):
            match = pagebreak_pattern.search(r_chunk)
            if match:
                current_file = match.group(1).strip()
                current_page = int(match.group(2))
            # if no match, inherit the previous metadata (of chunk "below")

            all_chunks.append({
                "chunk_index": chunk_counter,
                "markdown": r_chunk,
                "filename": current_file,
                "page_number": current_page
            })
            chunk_counter += 1

        # reverse back to original document order
        all_chunks.reverse()

        return all_chunks
    
    def create_embeddings(self, chunks_with_metadata: list) -> list:
        """
        Create embeddings for each chunk while keeping metadata.
        """
        texts = [c["markdown"] for c in chunks_with_metadata]
        print(f"Creating embeddings for {len(texts)} chunks...")
        embeddings_list = self.embedding_model.embed_documents(texts)

        final_chunks_with_embeddings = []
        for c, emb in zip(chunks_with_metadata, embeddings_list):
            final_chunks_with_embeddings.append({
                "embedding": emb,
                "chunk_index": c["chunk_index"],
                "markdown": c["markdown"],
                "filename": c["filename"],
                "page_number": c["page_number"]
            })

        print("Embeddings created.")
        return final_chunks_with_embeddings
    
    def upload_embeddings_to_search(self, chunks_with_embeddings: list, batch_size: int = 50):
        """
        Upload a list of chunks with embeddings to Azure Cognitive Search.
        """
        print(f"Uploading {len(chunks_with_embeddings)} chunks to Azure Cognitive Search...")
        documents = []

        for chunk in chunks_with_embeddings:
            doc = {
                "chunk_id": uuid.uuid4().hex,
                "user_id": self.user_id,
                "file_name": chunk["filename"],
                "page_number": chunk["page_number"],
                "chunk_index": chunk["chunk_index"],
                "content": chunk["markdown"],
                "embedding": chunk["embedding"]
            }
            documents.append(doc)

            # Upload in batches
            if len(documents) >= batch_size:
                search_client.upload_documents(documents=documents)
                print(f"Uploaded {len(documents)} documents")
                documents = []

        # Upload remaining documents
        if documents:
            search_client.upload_documents(documents=documents)
            print(f"Uploaded {len(documents)} documents")

        print("All embeddings uploaded to Azure Cognitive Search.")
