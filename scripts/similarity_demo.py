"""See embeddings with your own eyes: run  uv run python -m scripts.similarity_demo

Prints the first numbers of a vector, then how close each sentence is to a question.
Edit SENTENCES or QUESTION and run it again to experiment.
"""

from app.rag.embeddings import cosine_similarity, get_embedder

SENTENCES = [
    "Revenue grew 12% this year",
    "Sales increased compared to last year",
    "Operating margin fell due to higher wage costs",
    "The board declared a dividend of 28 rupees per share",
    "The cat sat on the mat",
    "Was profit 46000 crore ? ",
]
QUESTION = "How did sales change?"


def main() -> None:
    embedder = get_embedder()
    vectors = embedder.embed_documents(SENTENCES)

    print(f"Each text becomes {embedder.dimension} numbers.")
    print("First 5 numbers of sentence 1:", [round(x, 4) for x in vectors[0][:5]])

    for label, query_vector in [
        ("WITH the query prefix", embedder.embed_query(QUESTION)),
        ("WITHOUT the prefix", embedder.embed_documents([QUESTION])[0]),
    ]:
        print(f'\nQuestion: "{QUESTION}"  ({label})')
        scores = sorted(
            ((cosine_similarity(query_vector, v), s) for v, s in zip(vectors, SENTENCES)),
            reverse=True,
        )
        for score, sentence in scores:
            print(f"  {score:.3f}  {sentence}")


if __name__ == "__main__":
    main()
