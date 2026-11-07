import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import polars as pl
    import polars.selectors as cs
    import altair as alt
    import seaborn as sns
    import matplotlib.pyplot as plt
    from src.util.ontology_loader import load_ontology
    from src.util.dataset_analise import raio_x,perfil,check
    import pygwalker as pyg
    alt.data_transformers.enable('marimo_csv')  
    return mo, pl


@app.cell
def _(pl):
    df = pl.read_parquet('data/processed/wobs.parquet')
    return (df,)


@app.cell



@app.cell
def _(df):
    df.schema
    return


if __name__ == "__main__":
    app.run()
