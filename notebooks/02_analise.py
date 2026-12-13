import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import polars as pl
    import altair as alt


    alt.data_transformers.enable('marimo_csv')  # Em vez de 'vegafusion'
    return (pl,)


@app.cell
def _(pl):
    df = pl.read_parquet('data/processed/wobs.parquet')
    return (df,)


@app.cell
def _(df):
    amostra = df.sample(3)
    return (amostra,)


@app.cell
def _(amostra):
    amostra.schema


@app.cell
def _(df):
    df_confirmado = (
        df.filter('is_confirmed').explode('ent_character').group_by('ent_character').len()
    ).head(10).sort('len', descending=True)
    df_confirmado


@app.cell
def _(df, pl):
    df.filter('is_confirmed').explode('ent_character').filter(pl.col('ent_character') == 'shallan')


@app.cell
def _(df, pl):
    df.filter(pl.col('ent_books').list.contains('warbreaker')).unique()


@app.cell
def _(df, pl):
    perguntas_nightblood = df.filter(pl.col('full_text').str.contains_any([ 'Warbreaker: Nightblood', 'Warbreaker sequel', 'warbreaker sequel', 'warbreaker 2']))['full_text'].to_list()
    return (perguntas_nightblood,)


@app.cell
def _(perguntas_nightblood):
    for i, pergunta in enumerate(perguntas_nightblood):
        print(pergunta)
        print(f'\n\n perguta: {i} \n\n')
        print(50 *'*')
    
    return


@app.cell
def _():

    
    
    return


if __name__ == "__main__":
    app.run()
