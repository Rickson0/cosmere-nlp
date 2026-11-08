import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import polars as pl
    import polars.selectors as cs
    import nltk 
    from nltk.tokenize import word_tokenize
    from nltk.corpus import stopwords
    from src.util.limpeza_html import limpar_html
    nltk.download('punkt')
    nltk.download('punkt_tab')
    nltk.download('stopwords')
    return cs, limpar_html, pl, stopwords, word_tokenize


@app.cell
def _(cs, limpar_html, pl, stopwords, word_tokenize):
    stop_words = set(stopwords.words('english'))
    stop_words

    df = pl.read_parquet('data/processed/wobs.parquet').select(
        'id',
        cs.string().exclude('event','event_date',)
    ).unique().with_columns(
        pl.col('date').str.to_date(),
        pl.col('year').str.to_integer()
    ).with_columns(
        question_processed = pl.col('question').str.strip_chars().str.to_lowercase(),
        answer_processed = pl.col('answer').str.strip_chars().str.to_lowercase(),
        text_full_processed = pl.col('full_text').str.strip_chars().str.to_lowercase()
    ).with_columns(
        cs.ends_with('_processed').map_elements(limpar_html, return_dtype=pl.String)
    ).with_columns(
        cs.ends_with('_processed').str.replace_all(r'[^\w\s]','')
    ).with_columns(
        cs.ends_with('_processed').map_elements(word_tokenize, return_dtype=pl.List(pl.String)).name.suffix('_tokenized')
    ).with_columns(
        cs.ends_with('_tokenized').list.set_difference(stop_words)
    )

    df
    return (df,)


@app.cell
def _(df):
    df.write_parquet('data/processed/wob_processed_nlp.parquet')
    return


if __name__ == "__main__":
    app.run()
