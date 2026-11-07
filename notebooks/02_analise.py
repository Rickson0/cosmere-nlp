import marimo

__generated_with = "0.25.2"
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
    return


@app.cell
def _(df):
    df_confirmado = (
        df.filter('is_confirmed').explode('ent_character').group_by('ent_character').len()
    ).head(10)
    df_confirmado
    return


@app.cell
def _(df, pl):
    df.filter('is_confirmed').explode('ent_character').filter(pl.col('ent_character') == 'shallan')
    return


@app.cell
def _(sin):
    sin
    return


@app.cell
def _(df, pl):
    df.filter(pl.col('ent_books').list.contains('warbreaker')).unique()
    return


@app.cell
def _():
    return


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
