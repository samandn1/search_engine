Assignment 3: Search Engine (Developer Version)
Group Name: GAS 
Samantha Nguyen, Alisha Mishra, Gracy Sutaria, Nada Eldin

 ----------------------------------------
#               HOW TO RUN
 ----------------------------------------

The search engine runs in two stages.
1. Build the index
2. Launch the web gui using streamlit

## Setup

Install the dependencies:
```bash
pip install streamlit beautifulsoup4
```

Put the 'DEV' folder containing the crawled pages in build_index(), located in main,py

### Step 1: Build the Index ('main.py')
```bash
python main.py
```

This reads every page in 'DEV', builds the inverted index, and saves the files the search engine needs

| File | Contents |
|---|---|
| `inverted_index.py` | Parsing, postings, merging, lexicon |
| `main.py` | Builds the index (run once) |
| `anchor_index.py` | Anchor text collection and indexing |
| `duplicates.py` | Exact and near-duplicate detection |
| `search.py` | Query processing and ranking |
| `app.py` | Streamlit search interface |


*Note:* The index takes a while to load. Only rerun when changes are made to the indexing code.

### Step 2: Search ('app.py')

```bash
streamlit run app.py
```

This opens the search page in your browser at `http://localhost:8501`. Type a query and press Enter to see ranked results with titles and URLs.

Run both commands from the project folder because the app loads the index files using relative paths. 
Step 1 must finish before step 2, or the app will fail with a "file not found" error.

### Command-line search

To search from the terminal instead of the browser:

```bash
python search.py
```

 ----------------------------------------
#         BUILDING INVERTED INDEX
 ----------------------------------------
We built our inverted index by processing the JSON documents in the DEV dataset, 
extracting HTML content using BeautifulSoup, and tokenizing the text through lowercasing, 
alphanumeric filtering, and Porter stemming. 
We also generated 2-grams and 3-grams to support phrase-based searching. 
Each unique token was mapped to a posting list containing the document ID, term frequency, 
and HTML field information, such as title, headings, and bold text. To improve search relevance, 
we also extracted anchor text from hyperlinks and incorporated it into the final index. 
We implemented exact and near-duplicate detection to avoid indexing redundant pages. 
To maintain a small memory footprint, we periodically saved partial indexes to disk after 
processing 15,000 accepted documents and cleared the in-memory postings.
We merged the partial indexes in smaller batches, combining their sorted postings into a single 
index without loading all the files into memory at once.


----------------------------------------
#                SEARCHING
----------------------------------------
We implemented search by tokenizing and stemming the user's query using the same
preprocessing techniques used during indexing. We used the lexicon to retrieve
posting lists directly from the index without loading the entire index into memory.
We sorted the posting lists by length and intersected them to retrieve documents
containing the query terms using Boolean AND retrieval.
To improve ranking, we implemented weighted TF-IDF scoring, assigning higher
importance to terms appearing in titles, headings, bold text, and anchor text.
We assigned weights of 4 to titles, 3 to h1 headings, 2 to h2 headings,
1.5 to h3 headings, 1 to bold text, and 2 to anchor text.
We used logarithmic term frequency and inverse document frequency to calculate
relevance scores. We also applied document length normalization to reduce bias
toward longer documents. Finally, we sorted the matching documents by their
relevance scores to return the highest-ranked results first.

----------------------------------------
#              EXTRA CREDIT 
----------------------------------------
----------------------------------------
#           ANCHOR TEXT INDEXING
 ----------------------------------------
We built our anchor text index alongside the main inverted index to avoid parsing HTML documents twice. 
During indexing, we extracted anchor text and stored its tokens with their target URLs and frequencies, 
since the target documents might not have been indexed yet. After processing all documents, we used a 
URL-to-document ID mapping to associate anchor text with indexed pages, discarding references to documents 
that were not included in the index. We then sorted the anchor records by token and document ID, combining 
duplicate entries and their frequencies. Finally, we merged the anchor index with the main inverted index, 
adding anchor text counts to the corresponding postings while maintaining a memory-efficient indexing process.


----------------------------------------
#                N GRAMS
----------------------------------------


 ----------------------------------------
#             DUPLICATE PAGES
 ----------------------------------------


----------------------------------------
#             WORD POSITIONS
----------------------------------------


----------------------------------------
#                 WEB GUI
 ----------------------------------------


