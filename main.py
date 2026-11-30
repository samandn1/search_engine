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


   # Test lexicon
    print("Lexicon entries:", len(lexicon))
    print("Academia offset:", inverted_index.lookup("academia", lexicon))

    # Test get_postings()
    postings = inverted_index.get_postings("academia", lexicon, "index.txt")

    # Test search function
    #search.test_search()
    print("Titles:", len(index.titles))
    print("Documents:", len(index.doc))
    print("\nPostings for 'academia':")
    for posting in postings[:10]:
        print(
            "DocID:", posting.docid,
            "Frequency:", posting.freq,
            "Fields:", posting.fields)
    print("Unique tokens:", unique_tokens)
    print("Lexicon entries:", len(lexicon))
    print("Match:", unique_tokens == len(lexicon)) # should match

if __name__ == "__main__":
    main()