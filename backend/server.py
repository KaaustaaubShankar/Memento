"""Memento backend: a Flask API over a patient's memory journal.

Journal entries live in Postgres (hosted on Tembo, with pg_vectorize for
semantic search). When the patient asks a question, the server:

  1. logs the question (repeated questions are a signal for clinicians),
  2. extracts keywords with KeyBERT and expands them with Wikipedia + ConceptNet,
  3. runs a vector search over journal entries for each expanded concept,
  4. asks GPT-3.5 to answer in the second person, citing the most relevant date.

Configuration comes from environment variables (see .env.example).
"""
import ast
import datetime
import os

import nltk
import psycopg2
import requests
from flask import Flask, jsonify, request
from keybert import KeyBERT
from nltk.corpus import wordnet
from nltk.data import find
from nltk.stem import WordNetLemmatizer
from openai import OpenAI

app = Flask(__name__)


def get_conn():
    """Open a connection to the journal database."""
    return psycopg2.connect(
        host=os.environ["DB_HOST"],
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ["DB_PASSWORD"],
        port=os.environ.get("DB_PORT", "5432"),
    )


@app.route('/questions', methods=['GET'])
def questions():
    """Return every question the patient has asked (for the doctor view)."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM questions;")
    rows = cur.fetchall()
    return jsonify({"results": rows})


@app.route('/insert', methods=['POST'])
def insert():
    """Add a journal entry (image link, text, last-write timestamp)."""
    linktoimage = request.form['linktoimage']
    entrytext = request.form['entrytext']
    lastwrite = request.form['lastwrite']

    conn = get_conn()
    cur = conn.cursor()
    entrydate = datetime.datetime.now().strftime("%Y-%m-%d")
    cur.execute("INSERT INTO journal (entrydate, linktoimage, entrytext, lastwrite) VALUES (%s, %s, %s, %s)", (entrydate, linktoimage, entrytext, lastwrite))
    conn.commit()

    return None


@app.route('/get', methods=['GET'])
def get():
    """Return all journal entries for the home-page cards."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM journal")
    rows = cur.fetchall()
    return jsonify({"results": rows})


@app.route('/get_column', methods=['get'])
def get_column():
    """Return a single column of the journal table."""
    column = request.args.get('column')

    conn = get_conn()
    query = "SELECT " + column + " FROM journal;"
    cur = conn.cursor()
    cur.execute(query)
    rows = cur.fetchall()
    return jsonify({"results": rows})


def extract_and_expand_concepts(doc):
    """Turn a question into a broad set of related concepts.

    KeyBERT picks the key words, Wikipedia intros add context keywords, and
    ConceptNet adds related, is-a, part-of, used-for and at-location concepts.
    """
    def download_nltk_data_if_needed(packages=['wordnet', 'averaged_perceptron_tagger']):
        for package in packages:
            try:
                find(f"corpora/{package}.zip")
            except LookupError:
                nltk.download(package, quiet=True)

    download_nltk_data_if_needed()
    lemmatizer = WordNetLemmatizer()

    def query_conceptnet_specific(word, relationships=['/r/RelatedTo', '/r/IsA', '/r/PartOf', '/r/UsedFor', "/r/AtLocation"], limit_per_relation=4):
        related_concepts = {}
        base_url = 'http://api.conceptnet.io/query'

        for relationship in relationships:
            related_concepts[relationship] = []
            url = f'{base_url}?node=/c/en/{word}&rel={relationship}&limit={limit_per_relation}'
            response = requests.get(url)
            if response.status_code == 200:
                data = response.json()
                for edge in data.get('edges', []):
                    related_node = edge['end']['label'] if edge['start']['label'].lower() == word.lower() else edge['start']['label']
                    weight = edge.get('weight', 0)
                    if related_node.lower() != word.lower():  # skip self references
                        related_concepts[relationship].append((related_node, weight))
            else:
                print(f"Failed to fetch data for relationship {relationship}. Status code: {response.status_code}")
        return related_concepts

    def get_wordnet_pos(word):
        tag = nltk.pos_tag([word])[0][1][0].upper()
        tag_dict = {"J": wordnet.ADJ, "N": wordnet.NOUN, "V": wordnet.VERB, "R": wordnet.ADV}
        return tag_dict.get(tag, wordnet.NOUN)

    def lemmatize_keywords(keywords):
        return [lemmatizer.lemmatize(keyword, get_wordnet_pos(keyword)) for keyword in keywords]

    def get_keywords(doc, threshold=0.5):
        kw_model = KeyBERT()
        keywords = kw_model.extract_keywords(doc, keyphrase_ngram_range=(1, 1), stop_words=None)
        filtered_keywords = [keyword[0] for keyword in keywords if keyword[1] >= threshold]

        if filtered_keywords:
            return lemmatize_keywords(filtered_keywords)
        # Nothing cleared the threshold: fall back to the single best keyword.
        highest_scoring_keyword = max(keywords, key=lambda x: x[1])
        return lemmatize_keywords([highest_scoring_keyword[0]])

    def get_and_process_wikipedia_summary(keywords):
        summaries_keywords = []
        for keyword in keywords:
            url = 'https://en.wikipedia.org/w/api.php'
            params = {'action': 'query', 'format': 'json', 'titles': keyword, 'prop': 'extracts', 'exintro': True, 'explaintext': True}
            response = requests.get(url, params=params)
            data = response.json()
            page = next(iter(data['query']['pages'].values()), {})
            summary = page.get('extract')
            if summary:
                summary_keywords = get_keywords(summary, 0.5)
                top_summary_keywords = sorted(summary_keywords, key=lambda x: x[1], reverse=True)[:3]
                summaries_keywords.extend(top_summary_keywords)

        return list(set(summaries_keywords))

    initial_keywords = get_keywords(doc)
    all_keywords = get_and_process_wikipedia_summary(initial_keywords)
    all_concepts = []

    for keyword in all_keywords:
        related_concepts_by_relationship = query_conceptnet_specific(keyword)
        for relationship, concepts in related_concepts_by_relationship.items():
            all_concepts.extend([concept for concept, weight in concepts])

    return list(set(all_concepts))


def vectorize_search(related_words):
    """Run a pg_vectorize semantic search for each concept; top 3 entries each."""
    conn = get_conn()
    cur = conn.cursor()

    results = []
    print(related_words)
    for word in related_words:
        cleaned_word = ''.join(letter for letter in word if letter.isalnum())

        query = """SELECT * FROM vectorize.search(
    job_name => 'find_content',
    query => '""" + cleaned_word + """',
    return_columns => ARRAY['entrydate', 'entrytext'],
    num_results => 3
);"""
        cur.execute(query)
        rows = cur.fetchall()
        for row in rows:
            results.append(row)

    conn.close()
    return results


@app.route('/answer_question', methods=['GET'])
def answer_question():
    """Answer a patient's question from their own journal.

    Returns [date, summary], e.g.
    ['2021-10-05', "Dave is more than a son; he's your bridge to the past ..."]
    """
    question = request.args.get('question')

    # Log every question: how often a patient re-asks is useful to clinicians.
    conn = get_conn()
    cur = conn.cursor()
    query = "INSERT INTO questions (question) VALUES (%s);"
    cur.execute(query, (question,))
    conn.commit()
    print("inserted")

    related_words = extract_and_expand_concepts(question)
    tembostuff = vectorize_search(related_words)

    results = generate_summary_and_extract_list(str(question), str(tembostuff))
    return jsonify({"results": results})


def generate_summary_and_extract_list(user_message, data_dump):
    """Ask GPT-3.5 for a warm, second-person answer grounded in the retrieved entries."""
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

    message = f"You are an assistant who summarizes in 2nd person the diary entries for an Alzheimer's patient to refresh their memory based on 'entrytext:' and return also the most relevant date in [summary, date] format, feel free to correct the user if the prompt is obviously contradicting data. The data is below and has ('entrydate', 'entrytext', and 'similarity_score'). Similarity_score is equivalent to the importance of the sentence. {data_dump} THE RETURN MUST BE A LIST IN [DATE, summary] the summary is a general answer to the users question while inferring from their past memories. The list should have only 1 SINGULAR element."
    response = client.chat.completions.create(
        model="gpt-3.5-turbo-0125",
        messages=[
            {"role": "system", "content": message},
            {"role": "user", "content": user_message},
        ]
    )
    # The model replies with a stringified Python list; parse it back.
    stringified_list = response.choices[0].message.content
    extracted_list = ast.literal_eval(stringified_list)
    return extracted_list


if __name__ == '__main__':
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 6000)), debug=True)
