import os
import json
import chromadb

# Custom lightweight embedding function to avoid massive sentence-transformers/torch dependencies
class SimpleEmbeddingFunction(chromadb.EmbeddingFunction):
    """
    A pure-Python bag-of-words / hashing embedding function.
    Generates a 384-dimensional normalized vector from text tokens.
    Sufficiently accurate for matching small document sets (e.g. 15 sports facts).
    """
    def __call__(self, input: chromadb.Documents) -> chromadb.Embeddings:
        embeddings = []
        for text in input:
            vec = [0.0] * 384
            words = text.lower().split()
            for word in words:
                # Stable hashing function for words
                h = 0
                for char in word:
                    h = (h * 31 + ord(char)) & 0xFFFFFFFF
                idx = h % 384
                vec[idx] += 1.0
            
            # Normalize vector to unit length
            mag = sum(x*x for x in vec) ** 0.5
            if mag > 0:
                vec = [x / mag for x in vec]
            embeddings.append(vec)
        return embeddings

def get_chroma_client():
    """Initializes and returns a persistent ChromaDB client saving to disk."""
    os.makedirs("./chroma_db", exist_ok=True)
    return chromadb.PersistentClient(path="./chroma_db")

def setup_and_populate_db(json_file_path="./data/sports_facts.json"):
    """
    Reads the offline JSON facts, creates a collection, and populates it.
    """
    client = get_chroma_client()
    embedding_fn = SimpleEmbeddingFunction()

    # Get or create collection
    collection = client.get_or_create_collection(
        name="sports_history",
        embedding_function=embedding_fn
    )

    # Check if the database has already been populated
    if collection.count() > 0:
        print(f"Database already populated with {collection.count()} facts.")
        return collection

    # Check if data file exists
    if not os.path.exists(json_file_path):
        print(f"Error: Raw fact data file not found at {json_file_path}")
        return collection

    # Load and parse facts
    with open(json_file_path, "r", encoding="utf-8") as f:
        facts_list = json.load(f)

    documents = []
    metadata_list = []
    ids = []

    for idx, item in enumerate(facts_list):
        documents.append(item["fact"])
        metadata_list.append({"sport": item["sport"]})
        ids.append(f"fact_{idx}")

    # Bulk add vectors to collection
    collection.add(
        documents=documents,
        metadatas=metadata_list,
        ids=ids
    )
    print(f"Successfully vectorized and stored {len(documents)} facts.")
    return collection

def query_historic_facts(sport, query_text, n_results=2):
    """
    Queries ChromaDB for historic documents relating to a sport.
    Filters database elements to match the selected sport category.
    """
    client = get_chroma_client()
    embedding_fn = SimpleEmbeddingFunction()
    collection = client.get_or_create_collection(
        name="sports_history",
        embedding_function=embedding_fn
    )

    # Query with metadata filtering so we only get facts for our target sport
    results = collection.query(
        query_texts=[query_text],
        n_results=n_results,
        where={"sport": sport}
    )

    # Return matched documents list (or empty list if none found)
    return results.get("documents", [[]])[0]
