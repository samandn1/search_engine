import inverted_index 
import search

from anchor_index import build_anchor_index, merge_anchor_with_main

def main():

    index, partial_index_files, partial_anchor_files = inverted_index.build_index("DEV", offload=5000)

    inverted_index.merge_partial_indexes(partial_index_files, "main_index.txt")
    build_anchor_index(partial_anchor_files, "url_doc_map.tsv", "anchor_index.txt")
    unique_tokens = merge_anchor_with_main("main_index.txt", "anchor_index.txt", "index.txt")
    

    inverted_index.report(len(index.doc), unique_tokens, "index.txt")

    # Build and save lexicon
    lexicon = inverted_index.build_lexicon("index.txt")

    print("Indexing complete!")
    print("Documents:", len(index.doc))
    print("Unique tokens:", unique_tokens)
    print("Lexicon entries:", len(lexicon))



if __name__ == "__main__":
    main()