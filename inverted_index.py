import os
import json
import re
import math
import time
from bs4 import BeautifulSoup
from nltk.stem import PorterStemmer
import duplicates
from anchor_index import extract_anchors, AnchorCollector, normalize_url, merge_main_partials

stemmer = PorterStemmer()
# To Do:
# Fetch all local documents 
# Parse json and extract text
# Tokenize text 
# Create a dictionary of terms and their corresponding document IDs
# Map with tokens as the keys and a list of corresponding postings.

class Posting:
    def __init__(self, docid, freq, fields):
        self.docid = docid
        self.freq = freq   # change to tfidf when we implement it later
        self.fields = fields # fields are where/how the token appeared (i.e. Header, bold)
                            # fields should probably look like this: {"html_field_tag": number of occurences}
                            # {"title": 1, "h1": 2, "h3":0, "bold": 2}
    def increase_frequency(self, field=None):
        # increase the freq of the token and where they show up in the fields
        # maybe change later 
        self.freq += 1
        if field is not None:
            self.fields[field] = self.fields.get(field, 0) + 1 # if field exists add 1, if not default 1

class InvertedIndex:
    def __init__(self):
        # use a dictionary to store the index
        # the keys are tokens and the values are lists of postings
        self.index = {}
        self.doc_lengths = {} # for cosine similarity
        # store docID to url
        self.doc = {}
        # collect tiles of each url
        self.titles = {}

    def add_posting(self, url, docID, token_counts, field_counts, token_positions=None):
        self.doc[docID] = url
        # length of the document's tf vector: sqrt(sum of (1 + log(tf))^2)
        self.doc_lengths[docID] = math.sqrt(sum((1 + math.log(freq)) ** 2 for freq in token_counts.values()))
        for token, freq in token_counts.items():
            # get the field counts for current token
            fields = dict(field_counts.get(token, {}))

            # store the token's positions as a comma separated string
            if token_positions and token in token_positions:
                fields["pos"] = ",".join(map(str, token_positions[token]))

            # create positng object for each token and add it to the index
            posting = Posting(docID, freq, fields) 

            # checks for new token
            if token not in self.index:
                self.index[token] = []
            # add the posting to the list of postings for the token
            self.index[token].append(posting)

    def save_documents(self):
        with open("doc.json", "w", encoding="utf-8") as f:
            json.dump(self.doc,f)
        with open("doc_lengths.json", "w", encoding="utf-8") as f:
            json.dump(self.doc_lengths, f)
        with open("titles.json", "w", encoding="utf-8") as f:
            json.dump(self.titles, f)
    
    def save_index(self, filename):
        # loop through every token and its posting list
        # sort the postings by docid (least to greatest) for the boolean querys later
        # loop through every Posting object for this token
        # use json.dumps to convert fields dictionary to a compact string
        # format: docid:frequency:fields
        # write token and its postings
        # each line in the file will be for one token like below
        # token docid:frequency:fields docid:frequency:fields ...
        # Write postings directly to avoid duplicating a large posting list in RAM.
        with open(filename, "w", encoding="utf-8") as f:
            for token, postings in sorted(self.index.items()):
                f.write(token)
                for posting in sorted(postings, key=lambda p: p.docid):
                    fields = json.dumps(posting.fields, separators=(",", ":"))
                    f.write(f" {posting.docid}:{posting.freq}:{fields}")
                f.write("\n")

    def clear(self):
        # need to ofload the index from memory
        self.index.clear()


def read_data(folder_path):
    """ 
    Reads the json files in the DEV data folder.
    Yields the webpage's docid, url, and html content.
    """
    docid = 1      # docid starts at 1

    for root, dirs, files in os.walk(folder_path):
        dirs.sort() # sort the directories so that the docids 
                    # for each webpage stays consistent across everyone's devices

        for filename in sorted(files):
            if not filename.endswith(".json"):
                continue
            
            filepath = os.path.join(root, filename)

            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                url = data.get("url", "")
                content = data.get("content", "")

                yield docid, url, content    # yield the results so that we don't write everything into ram 

                docid += 1
            except (OSError, ValueError) as e:
                print(f"Error reading {filepath}: {e}")

def tokenize(text):
    # Extract all alphanumeric sequences
    tokens = re.findall(r"[a-zA-Z0-9]+", text.lower())

    # Stem every token (including stop words)
    return [stemmer.stem(token) for token in tokens]

def ngram(tokens, n):
    # Used for 2-gram and 3-gram indexing
    # join using hyphen
    return ['-'.join(tokens[i:i+n]) for i in range(len(tokens)-n+1)]

def process_html(html, source_url):
    soup = BeautifulSoup(html, "html.parser")

    # Remove non-visible content
    for tag in soup(["script", "style"]):
        tag.decompose()

    # Extract readable text
    tokens = tokenize(soup.get_text(separator=" ", strip=True))

    # track important HTML fields for each token
    # looks like {"word1": {"title": 1, "h1": 1}, "word2": {"bold": 4}}
    field_counts = {}

    # map the html tags to how we're going to categorize them in the index
    # note that "p" is not included because its not an important tag
    field_tags = {
        "title": "title",
        "h1" : "h1",
        "h2": "h2",
        "h3" : "h3",
        "b" : "bold",    # "b" and "strong" are categorized the same
        "strong" : "bold"
    }

    title_tag = soup.find('title')
    title_text = title_tag.get_text(strip=True) if title_tag else ''

    for tag_name, field in field_tags.items(): # loop through every html field tag type
        # find all occurances of the current field tag
        for element in soup.find_all(tag_name): 
            # don't count nested matching tags twice like 
            # <h1> <h1> word <h1> <h1> but 
            # <h1> <b> word <b> <h1> will be counted separately
            if element.find_parent(tag_name): 
                continue

            # tokenize the field's text
            field_tokens = tokenize(element.get_text(separator=" ", strip=True))

            # update the tokens' corresponding field count
            for token in field_tokens:
                # check if the token is unseen. initialize empty dict if so
                if token not in field_counts:
                    field_counts[token] = {}
               
                # if the field doesn't exist yet for the token, .get() initializes a new key for the field with count=0
                # Add 1 to the count
                field_counts[token][field] = field_counts[token].get(field, 0) + 1

    # Extract anchors from the same BeautifulSoup object (no second HTML parse)
    anchors = extract_anchors(soup, source_url, tokenize)

    return tokens, field_counts, anchors, title_text



def build_index(folder_path, offload = 15000, anchor_batch_size = 25000):
    inverted_index = InvertedIndex()
    # list to keep track of the partial index files
    partial_index_file = []  
    last_doc_offloaded = 0
    detector = duplicates.DuplicateDetector()  # tracks pages we've already indexed
    anchor_collector = AnchorCollector(batch_size=anchor_batch_size)

    # Save accepted URL/docID pairs for disk-based anchor target matching 
    with open("url_doc_map.tsv", "w", encoding="utf-8") as url_map:
        for docid, url, content in read_data(folder_path):
            tokens, field_counts, anchors, title_text = process_html(content, url) # get tokens and field-counts
            token_counts = {} # dictionary to keep track of each token's freq {"token": 1}
            token_positions = {} # where each token appears in the page {"token": [3, 17, 40]}
       
            for position, token in enumerate(tokens):
                if token not in token_counts:  # create a new key value pair for a new token
                    token_counts[token] = 0
                token_counts[token] += 1 # increment the freq

                # record this token's position (word number) in the page
                if token not in token_positions:
                    token_positions[token] = []
                token_positions[token].append(position)

            if docid % 1000 == 0:  # PROGRESS MARKERS delete later
                print(f"Processed {docid} documents", flush=True)
        
            # skip exact and near duplicate pages so they aren't indexed twice
            if detector.is_duplicate(tokens, token_counts):
                continue

            # add 2-grams and 3-grams to the token_counts dictionary
            for gram in ngram(tokens, 2) + ngram(tokens, 3):
                token_counts[gram] = token_counts.get(gram, 0) + 1   

            inverted_index.titles[docid] = title_text[:100] # restrict to 100 char
            
            # add the document's tokens to the inverted index
            inverted_index.add_posting(url, docid, token_counts, field_counts, token_positions)
            normalized = normalize_url(url)
            if normalized is not None:
                url_map.write(f"{normalized}\t{docid:012d}\n")
            # Collect incoming anchor text in bounded on-disk batches
            anchor_collector.add(anchors)
            last_doc_offloaded += 1


            if last_doc_offloaded >= offload:
                offload_index(inverted_index, partial_index_file)
                last_doc_offloaded = 0
    
    if inverted_index.index:
        offload_index(inverted_index, partial_index_file) # saves leftover pages after loop
    partial_anchor_files = anchor_collector.finish()
    inverted_index.save_documents()
    print(f"skipped {detector.exact_dups} exact duplicates and {detector.near_dups} near duplicates")
    return inverted_index, partial_index_file, partial_anchor_files

def offload_index(inverted_index, partial_index_file):
    path = f"partial_indexes_{len(partial_index_file)}.txt"
    inverted_index.save_index(path)
    partial_index_file.append(path)
    inverted_index.clear() 

def merge_partial_indexes(partial_files, output_file):
    # Use the bounded posting-level disk merge instead of loading entire token lines.
    # Original merge comments are retained below for reference; the old method
    # concatenated posting strings and could create large in-memory lines.
    # open every partial index file at once
    # read the first row of each file -> (token, postings)
    # find the alphabetically smallest token among the current lines
    # combine postings from every file whose current token is the smallest
    # files are in docid order, so joining them in file order keeps postings sorted
    return merge_main_partials(partial_files, output_file)

def read_next(f):
    # read one line and split it into (token, postings). returns None at end of file
    line = f.readline()
    if not line:
        return None
    token, postings = line.rstrip("\n").split(" ", 1)
    return (token, postings)

def report(num_docs, unique_tokens, index_file):
    # divide by 1024 to convert  bytes to KB
    # index_file will be a txt file. 
    # assignment wants a pdf report, so might have to change this
    size = os.path.getsize(index_file) / 1024 
    with open("report.txt", "w") as f:
        f.write(f"Number of indexed documents: {num_docs}\n")
        f.write(f"Number of unique tokens: {unique_tokens}\n")
        f.write(f"Index size: {size:.2f} KB\n")


def build_lexicon(index_file):
    # Build a lexicon file so that we can find each token's location in the index file,
    # without searching through the entire file --> avoids loading in the index in memory (Developer contraints)
    # A lexicon is a dictionary that maps each token to its location (byte offset) in the inverted index file.
    # lexicon = {"token1": 10} means token1's postings list start at byte position 18.
    # with the byte location, we can use .seek() to jump to that byte in the file to read.
    # open the index file with "rb" = read binary (so read it in binary mode (bytes instead of strings)
    # Get the current byte position
    # Read one line
    # Stop at the end of the file
    # Extract the token before the first space.
    # Store token and its byte position
    # Save lexicon to a JSON file
    # Read fixed-size blocks so long posting lines do not fill RAM.
    lexicon = [] # every 100th token and its spot in lexicon.txt (only this is loaded by search)
    count = 0
    out = open("lexicon.txt", "wb") # full lexicon on disk
    with open(index_file, "rb") as f:
        position = 0
        line_start = 0
        token_bytes = bytearray()
        reading_token = True
        while True:
            block = f.read(65536)
            if not block:
                break
            for b in block:
                if reading_token:
                    if b == 32:
                        if count % 500 == 0:
                            lexicon.append([token_bytes.decode("utf-8"), out.tell()])
                        out.write(bytes(token_bytes) + b"\t" + str(line_start).encode() + b"\n")
                        count += 1
                        token_bytes.clear()
                        reading_token = False
                    elif b == 10:
                        token_bytes.clear()
                        line_start = position + 1
                    else:
                        token_bytes.append(b)
                elif b == 10:
                    reading_token = True
                    line_start = position + 1
                position += 1
    out.close()
    with open("lexicon.json", "w", encoding="utf-8") as f:
        json.dump(lexicon, f)
    return lexicon

def lookup(token, lexicon):
    # lexicon = every 500th token and where it is in lexicon.txt
    # find the last of those tokens that comes before (or is) the token
    start = None
    for lexicon_token, position in lexicon:
        if lexicon_token > token:
            break
        start = position
    if start is None:
        return None

    # jump there in lexicon.txt and read forward until we find the token
    with open("lexicon.txt", "rb") as f:
        f.seek(start)
        for _ in range(500):
            line = f.readline()
            if not line:
                break
            current, offset = line.rstrip(b"\n").split(b"\t")
            if current.decode("utf-8") == token:
                return int(offset)
    return None

def get_postings(token, lexicon, index_file):
    # Given a specific token, get its postings list from the inverted_index file

    # Check if token exists
    offset = lookup(token, lexicon)
    if offset is None:
        return []

    # Open index in binary mode
    with open(index_file, "rb") as f:
        f.seek(offset) # Jump to the token's location # Jump to the token's location
        line = f.readline().decode("utf-8") # Read that token's line

    parts = line.strip().split(" ", 1) # Separate token from its postings

    if len(parts) < 2: # check whether the line has both a token and its posting list.
        return []

    postings = []

    for entry in parts[1].split():
        docid, freq, fields = entry.split(":", 2)

        postings.append(Posting(int(docid), int(freq), json.loads(fields)))

    return postings

def get_urls(postings, doc_urls, k=5):
    # turn a list of Posting objects into their urls ,top k only
    # doc_urls comes from doc.json
    urls = []
    for posting in postings[:k]:
        urls.append(doc_urls[str(posting.docid)])
    return urls





# def test_fields():
#     html = """
#     <html>
#         <head>
#             <title>Cat Dog</title>
#         </head>
#         <body>
#             <h1>Cat Dog</h1>
#             <p>Raining cats and dogs.</p>
#             <b>Cat Dog</b>
#         </body>
#     </html>
#     """

#     tokens, field_counts = process_html(html)
#     print("tokens: ", tokens)
#     print("Field counts: ", field_counts)

#     token_counts = {}
#     for token in tokens:
#         token_counts[token] = token_counts.get(token, 0) + 1

#     #test add_posting()
#     index = InvertedIndex()
#     index.add_posting(
#         "https://example.com",
#         1,
#         token_counts,
#         field_counts
#     )

#     posting = index.index["cat"][0]
    
#     print("docid: ", posting.docid)
#     print("freq: ", posting.freq)
#     print("fields: ", posting.fields)

# test_fields()