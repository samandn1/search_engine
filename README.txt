# Assignment 3: Search Engine (Developer Version)
# Group Name: GAS 
# Samantha Nguyen, Alisha Mishra, Gracy Sutaria, Nada Eldin

# ----------------------------------------
#               HOW TO RUN
# ----------------------------------------
#
#
#
#
#


# ----------------------------------------
#         BUILDING INVERTED INDEX
# ----------------------------------------
# We built our inverted index by processing the JSON documents in the DEV dataset, 
# extracting HTML content using BeautifulSoup, and tokenizing the text through lowercasing, 
# alphanumeric filtering, and Porter stemming. 
# We also generated 2-grams and 3-grams to support phrase-based searching. 
# Each unique token was mapped to a posting list containing the document ID, term frequency, 
# and HTML field information, such as title, headings, and bold text. To improve search relevance, 
# we also extracted anchor text from hyperlinks and incorporated it into the final index. 
# We implemented exact and near-duplicate detection to avoid indexing redundant pages. 
# To maintain a small memory footprint, we periodically saved partial indexes to disk after 
# processing 15,000 accepted documents and cleared the in-memory postings.
# We merged the partial indexes in smaller batches, combining their sorted postings into a single 
# index without loading all the files into memory at once.


# ----------------------------------------
#                SEARCHING
# ----------------------------------------
#
#
#
#
#
#
#



# ----------------------------------------
#              EXTRA CREDIT 
# ----------------------------------------
# ----------------------------------------
#           ANCHOR TEXT INDEXING
# ----------------------------------------
# We built our anchor text index alongside the main inverted index to avoid parsing HTML documents twice. 
# During indexing, we extracted anchor text and stored its tokens with their target URLs and frequencies, 
# since the target documents might not have been indexed yet. After processing all documents, we used a 
# URL-to-document ID mapping to associate anchor text with indexed pages, discarding references to documents 
# that were not included in the index. We then sorted the anchor records by token and document ID, combining 
# duplicate entries and their frequencies. Finally, we merged the anchor index with the main inverted index, 
# adding anchor text counts to the corresponding postings while maintaining a memory-efficient indexing process.
#
#
# ----------------------------------------
#                N GRAMS
# ----------------------------------------
#
#
#
#
#
#
# ----------------------------------------
#             DUPLICATE PAGES
# ----------------------------------------
#
#
#
#
#
#
#
# ----------------------------------------
#             WORD POSITIONS
# ----------------------------------------
#
#
#
#
#
# ----------------------------------------
#                 WEB GUI
# ----------------------------------------
#
#
#
#
#

