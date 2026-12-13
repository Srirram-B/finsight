# 001 — Vector Storage
Status: Approved · 2026-12-10

## 1. Purpose
Store text chunks with their embeddings in Postgres and return the chunks
closest in meaning to a query, with enough information to cite them.

## 2. Data model
### documents
| column      | type          | notes                                       |
|-------------|---------------|---------------------------------------------|
| id          | UUID, PK      |                                             |
| filename    | text          | shown in citations                          |
| company     | text          | e.g. "TCS"; used later for filtering        |
| fiscal_year | text          | e.g. "FY24" (Indian fiscal-year label)      |
| created_at  | timestamptz   |                                             |

### chunks
| column      | type          | notes                                               |
|-------------|---------------|-----------------------------------------------------|
| id          | UUID, PK      |                                                     |
| document_id | UUID, FK      | → documents.id, ON DELETE CASCADE                   |
| chunk_index | integer       | position of the chunk within its document           |
| content     | text          | the chunk's text                                    |
| page_number | integer       | needed for citations (project goal G3)              |
| embedding   | vector(384)   | bge-small output, normalised to length 1            |

Index: HNSW on chunks.embedding using cosine distance.

## 3. Interface
- Embedder.dimension -> 384
- Embedder.embed_documents(texts) -> list of 384-number vectors
- Embedder.embed_query(text) -> one 384-number vector (adds the bge query prefix)
- VectorStore.add_chunks(document_id, chunks) -> list of new chunk ids
- VectorStore.search(query, k) -> list of results, best first; each result has:
  chunk_id, content, page_number, filename, company, fiscal_year, score (0–1)

## 4. Acceptance tests
- T1. Given the model is loaded, when I embed any text, then I get exactly
      384 numbers and the vector's length is 1 (± 0.001).
- T2. Given "Revenue grew 12%", "Sales increased" and "The cat sat on the mat",
      when I compute similarities, then sim(revenue, sales) is higher than
      sim(revenue, cat) by at least 0.2.
- T3. Given 10 stored sentences including "Revenue grew 12%", when I search
      "how did sales change?" with k=3, then the revenue sentence is in the top 3.
- T4. Given a document with 3 chunks, when the document is deleted, then its
      3 chunks are deleted too.
- T5. Given an empty database, when I search, then I get an empty list, not an error.

## 5. Out of scope (for now)
- PDF parsing and chunking strategy (Week 1, later days).
- Keyword search and hybrid search (Week 2).
- Filtering by company or year in search (Week 2).
- Reranking (Week 2).
