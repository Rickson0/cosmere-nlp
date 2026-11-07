import polars as pl
def raio_x(df, nome="df"):
    resumo = df.select(
        pl.col("*").null_count().cast(pl.UInt32)
    )
    # mais simples: monta manualmente
    rows = []
    for c in df.columns:
        s = df[c]
        rows.append({
            "coluna": c,
            "dtype": str(s.dtype),
            "n_null": s.null_count(),
            "pct_null": round(100 * s.null_count() / df.height, 2),
            "n_unique": s.n_unique(),
            "exemplo": str(s.drop_nulls().head(1).to_list()[0])[:60] if s.n_unique() > 0 else "",
        })
    return pl.DataFrame(rows).sort("pct_null", descending=True)


def perfil(df):
    # 1) resumo por coluna
    rows = []
    for c in df.columns:
        s = df[c]
        row = {
            "coluna": c,
            "dtype": str(s.dtype),
            "n_null": s.null_count(),
            "pct_null": round(100 * s.null_count() / df.height, 2),
            "n_unique": s.n_unique(),
        }
        # extras por tipo
        if s.dtype == pl.List(pl.String):
            lens = s.list.len()
            row["lista_vazia"] = (lens == 0).sum()
            row["len_min"] = lens.min()
            row["len_max"] = lens.max()
        elif s.dtype == pl.List(pl.Struct):
            row["lista_vazia"] = (s.list.len() == 0).sum()
        elif s.dtype in (pl.Date, pl.Datetime):
            row["min"] = str(s.min())
            row["max"] = str(s.max())
        elif s.dtype == pl.Boolean:
            row["true"] = s.sum()
            row["false"] = (~s).sum()
        rows.append(row)
    return pl.DataFrame(rows).sort("pct_null", descending=True)
def check(df):
    problemas = []
    if df.null_count().sum_horizontal()[0] > 0:
        problemas.append(f"nulls: {df.null_count().sum_horizontal()[0]}")
    list_cols = [c for c in df.columns if isinstance(df[c].dtype, pl.List)]
    if list_cols:
        vazias = sum((df[c].list.len() == 0).sum() for c in list_cols if df[c].dtype == pl.List(pl.String))
        if vazias: problemas.append(f"listas vazias: {vazias}")
    if df.height != df.unique().height:
        problemas.append(f"duplicatas: {df.height - df.unique().height}")
    return "✅ limpo" if not problemas else "⚠️ " + " | ".join(problemas)

