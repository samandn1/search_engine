import inverted_index
import json
import time
import math
#from inverted_index import get_postings, Posting

def intersect(postings1, postings2):
    # Given 2 postings lists (sorted in ascending order) for 2 different tokens,
    # Return the intersection of docids
    common_docs = []
    p1 = 0
    p2 = 0

    # Lecture 15 psudeocode:
    while p1 < len(postings1) and p2 < len(postings2):
        if postings1[p1].docid == postings2[p2].docid: # check if the docid are the same. 
            common_docs.append(postings1[p1].docid)    # Add to list if so
            p1 += 1                                    # Move pointers forward
            p2 += 1
        elif postings1[p1].docid < postings2[p2].docid: # Move smallest pointer if no match
            p1 += 1
        else:
            p2 += 1

    return common_docs

def run_query(terms, lexicon, index_file, num_docs=None, doc_lengths=None):
    # list of postings for each token
    all_postings = []
    for term in terms:
        postings = inverted_index.get_postings(term, lexicon, index_file)
        if not postings:
            return []
        all_postings.append(postings)

    # want to sort all_postings by shortest length
    all_postings.sort(key=len)

    # gets first postings list
    result = all_postings[0]
    for post in all_postings[1:]:
        # intersect the current result with the next postings list
        common_docs = set(intersect(result, post))
        result = [p for p in result if p.docid in common_docs]

    if num_docs is not None:
        result = rank(result, all_postings, num_docs, doc_lengths)
    return result

    
def search(query, lexicon, index_file, num_docs=None, doc_lengths=None):
    tokens = inverted_index.tokenize(query)
    if not tokens:
        return []

    terms = tokens[:]
    if len(tokens) >= 2:
        # add 2-grams
        terms += inverted_index.ngram(tokens, 2) 
    if len(tokens) >= 3:
        # add 3-grams
        terms += inverted_index.ngram(tokens, 3)
    # remove duplicates 
    terms = list(dict.fromkeys(terms))  

    result = run_query(terms, lexicon, index_file, num_docs, doc_lengths)

    # if there isn't a result for the exact phrase
    if not result and len(tokens) > 1:
        # try again with just the individual tokens (no n-grams)
        words = list(dict.fromkeys(tokens))
        result = run_query(words, lexicon, index_file, num_docs, doc_lengths)
    return result


def rank(result, all_postings, num_docs, doc_lengths=None):
    # Score matching documents using TF-IDF with HTML field boosts
    keep = {p.docid for p in result}
    scores = {}

    for postings in all_postings:
        if not postings:
            continue

        # Rare terms receive higher IDF scores
        idf = math.log(num_docs / len(postings))

        for p in postings:
            if p.docid not in keep:
                continue

            # Start with the regular frequency of the word
            weighted_freq = p.freq

            # Give extra importance to words in HTML fields
            fields = p.fields or {}

            weighted_freq += (
                4 * fields.get("title", 0)
                + 3 * fields.get("h1", 0)
                + 2 * fields.get("h2", 0)
                + 1.5 * fields.get("h3", 0)
                + 1 * fields.get("bold", 0)
                + 2 * fields.get("anchor", 0)
            )

            # Logarithmic TF prevents repeated words from dominating
            tf = 1 + math.log(weighted_freq)

            # Add the TF-IDF contribution for this query term
            scores[p.docid] = (
                scores.get(p.docid, 0) + tf * idf
            )

    # cosine normalization: divide by document length so long pages don't win just by size
    if doc_lengths is not None:
        for docid in scores:
            scores[docid] /= doc_lengths[str(docid)]
    
    # proximity boost for the top pages (lecture 23: query term proximity)
    add_proximity_boost(scores, all_postings)
    # Return matching documents from highest to lowest score
    return sorted(
        result,
        key=lambda p: scores[p.docid],
        reverse=True
    )

PROXIMITY_TOP_K = 50   # only re-score the top 50 pages (keeps queries fast)
PROXIMITY_WEIGHT = 0.5 # max boost: +50% when the query words are next to each other

def add_proximity_boost(scores, all_postings):
    # boost pages where the query words appear close together
    # only single words have positions, n-gram postings are skipped
    word_postings = [plist for plist in all_postings if any("pos" in p.fields for p in plist)]
    if len(word_postings) < 2:
        return  # needs at least 2 query words

    top_docs = sorted(scores, key=scores.get, reverse=True)[:PROXIMITY_TOP_K]

    for docid in top_docs:
        # positions of each query word in this page
        positions = []
        for plist in word_postings:
            for p in plist:
                if p.docid == docid:
                    if "pos" in p.fields:  # anchor-only postings have no positions
                        positions.append([int(x) for x in p.fields["pos"].split(",")])
                    break
        if len(positions) < len(word_postings):
            continue

        window = smallest_window(positions)
        # ratio is 1 when the words are adjacent, smaller the further apart
        ratio = len(positions) / window
        scores[docid] *= 1 + PROXIMITY_WEIGHT * ratio

def smallest_window(positions):
    # smallest span of words containing every query word at least once
    events = sorted((pos, i) for i, plist in enumerate(positions) for pos in plist)
    counts = [0] * len(positions)
    covered = 0
    best = float("inf")
    left = 0
    for right in range(len(events)):
        pos, i = events[right]
        if counts[i] == 0:
            covered += 1
        counts[i] += 1
        # shrink from the left while every word is still covered
        while covered == len(positions):
            best = min(best, pos - events[left][0] + 1)
            left_word = events[left][1]
            counts[left_word] -= 1
            if counts[left_word] == 0:
                covered -= 1
            left += 1
    return best

# def test_intersect():
#     postings1 = [Posting(1, 1, {}), Posting(2, 2, {}), Posting(3, 1, {})]
#     postings2 = [Posting(1, 1, {}), Posting(2, 2, {}), Posting(3, 1, {}), Posting(4, 4, {})]
#     print(intersect(postings1, postings2))

# test_intersect()

# def test_search():
#     # Example test for the search function
#     fake = {
#         "milk":  [inverted_index.Posting(1, 1, {}), inverted_index.Posting(2, 2, {}), inverted_index.Posting(3, 1, {})],
#         "cookies":  [inverted_index.Posting(1, 1, {}), inverted_index.Posting(2, 2, {}), inverted_index.Posting(3, 1, {}), inverted_index.Posting(4, 4, {})],
#         "chocolate": [inverted_index.Posting(2, 1, {}), inverted_index.Posting(4, 1, {})],
#     }

#     # temporarily replace the real file lookup with the fake dictionary
#     real_get_postings = inverted_index.get_postings
#     inverted_index.get_postings = lambda token, lexicon, index_file: fake.get(token, [])

#     def docids(query):
#         return [p.docid for p in search(query, None, None)]

#     print(docids("milk"))            # [1, 2, 3]
#     print(docids("milk cookie"))    # [1, 2, 3]
#     print(docids("milk cookie chocolate"))   # [2]  (only page 2 has all three)
#     print(docids("milk bird"))       # []   (bird isn't in the index)
#     print(docids("Milk MILK"))       # [1, 2, 3]  (lowercased, duplicates removed)
#     print(docids("!!!"))            # []   (no tokens)




def run_search():
    # starts search interface in the console and loads lexicon and docid -> url map

    # load the lexicon (token -> byte offset in index.txt)
    # small enough to keep in memory, unlike full index
    with open("lexicon.json", "r", encoding="utf-8") as f:
        lexicon = json.load(f)

    # load docid -> url map so we can show urls instead of docids
    with open("doc.json", "r", encoding="utf-8") as f:
        doc_urls = json.load(f)

    # load docid -> document length for cosine normalization
    with open("doc_lengths.json", "r", encoding="utf-8") as f:
        doc_lengths = json.load(f)
    # keep asking for queries until the user presses enter on an empty line
    while True:
        query = input("\nSearch (or press Enter to quit): ").strip()
        if not query:
            break  # empty query -> quit

        # start timer to measure how long the search takes (<= 300 ms)
        start = time.time()

        # find all pages that contain every word in the query (boolean AND)
        results = search(query, lexicon, "index.txt", len(doc_urls), doc_lengths)

        # turn the top 5 Posting objects into urls
        urls = inverted_index.get_urls(results, doc_urls)

        # stop the timer and convert seconds -> milliseconds
        elapsed_ms = (time.time() - start) * 1000

        # print the results
        if not urls:
            print("No results found.")
        for i, url in enumerate(urls, 1):  # numbers the results starting at 1
            print(f"{i}. {url}")

        # show how many pages matched in total and how long the search took
        print(f"({len(results)} matching pages, {elapsed_ms:.1f} ms)")

if __name__ == "__main__":
    run_search()
