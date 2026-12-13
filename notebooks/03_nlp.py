import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import polars as pl
    import polars.selectors as cs
    from nltk import pos_tag,ne_chunk
    from nltk.stem import PorterStemmer
    from nltk.stem import WordNetLemmatizer
    from src.util.ontology_loader import load_entities
    import nltk
    import spacy
    nltk.download('wordnet')
    return WordNetLemmatizer, cs, pl, spacy


@app.cell
def _(WordNetLemmatizer, cs, pl, spacy):
    nlp = spacy.load('en_core_web_sm')
    words_lemmatized = WordNetLemmatizer()
    df = pl.read_parquet('data/processed/wob_processed_nlp.parquet').with_columns(
        cs.ends_with('_tokenized').list.eval(
            pl.element().map_elements(
                lambda word: words_lemmatized.lemmatize(word),return_dtype=pl.String
            )
        ).name.strip_suffix('_tokenized').name.suffix('_lemmatized')

    ).with_columns(
        cs.ends_with('_lemmatized').list.join(" ").name.suffix('_full')
    )


    return (df,)


@app.cell
def _(df):
    from sklearn.feature_extraction.text import TfidfVectorizer

    corpus = df['text_full_processed_lemmatized_full'].to_list()
    tfidf_vectorizer = TfidfVectorizer(
        max_df=0.95,
        min_df=2,
        max_features=1000,
        stop_words='english'
    )

    tfidf_matrix = tfidf_vectorizer.fit_transform(corpus)
    feature_names = tfidf_vectorizer.get_feature_names_out()


    return (tfidf_matrix,)


@app.cell
def _(tfidf_matrix):
    from sklearn.decomposition import NMF

    n_topicos = 10




    nmf_model = NMF(
        n_components=n_topicos, 
        random_state=42, 
        init='nndsvda'   
    )
    model = nmf_model.fit_transform(tfidf_matrix)
    model
    return


if __name__ == "__main__":
    app.run()
