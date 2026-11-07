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
    return pl, raio_x


@app.cell
def _(pl):
    df_raw = pl.read_parquet('data/processed/wobs.parquet')
    return (df_raw,)


@app.cell
def _(df_raw, raio_x):
    auditoria = raio_x(df_raw)
    auditoria
    return


@app.cell
def _(df_raw):
    df_clean = df_raw.unique()
    return (df_clean,)


@app.cell
def _(df_clean):
    df_clean['primary_intent','intents','question','answer']
    return


@app.cell
def _(df_clean, pl):
    df = df_clean
    N_PRIMARY = 15
    N_INTENT = 10
    SEED = 42

    samples = []

    # Amostragem por primary_intent
    for group in df.partition_by("primary_intent"):
        samples.append(
            group.sample(
                n=min(N_PRIMARY, group.height),
                seed=SEED,
            )
        )

    # Amostragem por cada categoria em intents
    all_intents = (
        df.select(pl.col("intents").explode())
        .drop_nulls()
        .unique()
        .to_series()
        .to_list()
    )

    for intent in all_intents:
        group = df.filter(pl.col("intents").list.contains(intent))

        samples.append(
            group.sample(
                n=min(N_INTENT, group.height),
                seed=SEED,
            )
        )

    # Consolidar e remover registros repetidos
    sample = (
        pl.concat(samples)
        .unique(subset=["id"])
        .select(
            "id",
            "date",
            "question",
            "answer",
            "intents",
            "primary_intent",
        )
        .sort("primary_intent")
    )

    print(f"Total de registros para validação: {sample.height}")
    return (sample,)


@app.cell
def _(sample):
    sample
    return


if __name__ == "__main__":
    app.run()
