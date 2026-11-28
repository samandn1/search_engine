import time
import json
import streamlit as st
import inverted_index
import search


st.title('Search Engine')

# can use the st.cache_resource decorator: works like a cache
# - the same query doesn't have to load every time
@st.cache_resource
def load_engine():
    # Build and save lexicon
    with open('lexicon.json', 'r', encoding='utf-8') as f:
        lexicon = json.load(f) 
    with open('doc.json', 'r', encoding='utf-8') as f:
        doc_urls = json.load(f)
    with open('doc_lengths.json', 'r', encoding='utf-8') as f:
        doc_lengths = json.load(f)
    with open('titles.json', 'r', encoding='utf-8') as f:
        titles = json.load(f)
    return lexicon, doc_urls, doc_lengths, titles

def show_results(r, docid, doc_urls, titles):
    # the key of the url is the docid
    url = doc_urls.get(str(docid), '')
    title = titles.get(str(docid))
    # check if there is no title
    if (not title):
        title = 'No Title'
    st.markdown(f'{r}: {title}')
    st.caption(url)
    

lexicon, doc_urls, doc_lengths, titles = load_engine()

query = st.text_input('Search:', placeholder='Search...')

if query:
    start = time.time()
    results = search.search(query, lexicon, 'index.txt', len(doc_urls), doc_lengths)
    elapsed_ms = (time.time() - start) * 1000

    if not results:
        st.info('No Results Found')
    else:
        st.caption(f'Found {len(results)} results for "{query}" in {elapsed_ms:.1f} ms')

        for r, posting in enumerate(results[:15], 1):
            #url = doc_urls.get(posting.docid)
            show_results(r, posting.docid, doc_urls, titles)
            #st.markdown(f'{r} [{url}]')
            #st.markdown(f'{r} [{title}]')
            #st.caption(f'{r["url"]}: score: {r["score"]}')
    #st.write(f'Searching for: {query}') 