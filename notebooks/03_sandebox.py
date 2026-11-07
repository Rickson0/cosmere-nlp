import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import altair as alt
    from vega_datasets import data

    return alt, data, mo


@app.cell
def _(data):
    cars = data.cars()
    stocks = data.stocks()
    cars.describe()
    return cars, stocks


@app.cell
def _(cars):
    cars.head()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Carregue o dataset cars e crie um gráfico de barras que mostre a contagem de carros por Origin.
    """)
    return


@app.cell
def _(alt, cars):
    chart = (
        alt.Chart(cars)
            .mark_bar()
            .encode(
                x = alt.X('Origin:N'),
                y = 'count():Q',
                tooltip=['Origin'],
       
            )
    )
    chart
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Exercício 2: Dispersão com Mapeamento Visual

        Objetivo: Praticar o mapeamento de variáveis para canais visuais (cor, tamanho).

        Tarefa: Crie um gráfico de dispersão com Horsepower no eixo x e Miles_per_Gallon no eixo y, colorindo os pontos pela Origin.

        Dicas: Use mark_point(). A codificação de cor é feita com color='Origin:N'.

        Solução esperada:
    """)
    return


@app.cell
def _(alt, cars):
    scatter = (
        alt.Chart(cars)
            .mark_point()
            .encode(
                    x='Horsepower:Q',
                    y='Miles_per_Gallon:Q',
                    color='Origin:N',
                    size='Miles_per_Gallon:Q',
                    opacity='Origin:N',
                    tooltip=['Horsepower',
                             'Miles_per_Gallon','Origin']
        ).properties(
                width='container'
        )

    )
    scatter
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Objetivo: Assimilar o uso de bins para variáveis quantitativas.

    Tarefa: Crie um histograma da coluna Acceleration.

    Dicas: No encode, use alt.X('Acceleration:Q', bin=True) para agrupar os valores e y='count()' para a frequência.

    Solução esperada:
    """)
    return


@app.cell
def _(alt, cars):
    histogram = (
        alt.Chart(cars)
            .mark_bar()
            .encode(
                x = alt.X('Acceleration:Q', bin=True),
                y = 'count():Q',
        
        
            )
    )
    histogram
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Nível 2: Transferência (Aplicação em Novos Contextos)

    Exercício 4: Gráfico de Linhas Múltiplas

        Objetivo: Transferir o conceito de codificação de cor para séries temporais.

        Tarefa: Use o dataset stocks e crie um gráfico de linhas mostrando a evolução do preço (price) ao longo do tempo (date), com uma linha para cada symbol.

        Dicas: mark_line() + x='date:T' + y='price:Q' + color='symbol:N'. Pode ser necessário filtrar alguns símbolos para não poluir o gráfico.

        Solução esperada:
    """)
    return


@app.cell
def _(alt, stocks):


    temporal_series = (
        alt.Chart(stocks)
            .mark_line()
            .encode(
                x='date:T',
                y='price:Q',
                color='symbol:N'
       
            ).transform_filter(
                alt.datum.symbol != 'GOOG'
            )
    )
    temporal_series
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Exercício 5: Seleção Interativa (Interval Selection)

        Objetivo: Transferir o conceito de interatividade para exploração de dados.

        Tarefa: Crie um gráfico de dispersão (Horsepower vs Miles_per_Gallon) que permita ao usuário selecionar uma região retangular e ver os pontos selecionados destacados.

        Dicas: Crie uma seleção com alt.selection_interval(), adicione-a ao gráfico com .add_params() e use alt.condition() na codificação de cor para destacar a seleção.

        Solução esperada:
    """)
    return


@app.cell
def _(alt, cars):
    brush = alt.selection_interval()

    scatter_interativo= (
        alt.Chart(cars)
            .mark_point()
            .encode(
                x = 'Horsepower:Q',
                y = 'Miles_per_Gallon:Q',
                color = alt.when(brush).then('Origin:N').otherwise(alt.value('steelblue'))
            ).add_params(brush)
    )
    scatter_interativo
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Objetivo: Transferir o uso de filtros declarativos para dentro da especificação do gráfico.

    Tarefa: Crie um gráfico de barras da contagem de carros por Cylinders, mas inclua apenas carros com Horsepower maior que 100.

    Dicas: Use .transform_filter(alt.datum.Horsepower > 100) antes ou depois do encode.

    Solução esperada:
    """)
    return


@app.cell
def _(alt, cars):
    horsepower_maior_cem = (
        alt.Chart(cars)
            .mark_bar()
            .encode(
                y='Cylinders:N',
                x='count():Q'
            ).transform_filter(
                alt.datum.Horsepower > 100
            )
    )
    horsepower_maior_cem
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Objetivo: Transferir a noção de composição visual combinando diferentes marcas.

    Tarefa: Combine um gráfico de linha (média de Miles_per_Gallon por Year) com pontos que representem os valores individuais no mesmo eixo.

    Dicas: Crie dois gráficos separados e use alt.layer(linha, pontos). Certifique-se de que as codificações de x sejam compatíveis (ex: Year:O para ambos ou Year:T).

    Solução esperada:
    """)
    return


@app.cell
def _(alt, cars):
    base = alt.Chart(cars).encode(x='Year:T')
    linha = base.mark_line().encode(y='mean(Miles_per_Gallon):Q')
    pontos = base.mark_point().encode(y='Miles_per_Gallon:Q')


    alt.layer(linha, pontos)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Objetivo: Generalizar a comparação de subgrupos criando painéis separados.

    Tarefa: Crie um gráfico de dispersão (Horsepower vs Miles_per_Gallon) e use facet para gerar um painel separado por Origin.

    Dicas: Use o método .facet('Origin:N') ou alt.Facet('Origin:N') dentro do encode. Ajuste columns se quiser controlar o layout.

    Solução esperada:
    """)
    return


@app.cell
def _(alt, cars):
    facet = (
        alt.Chart(cars)
            .mark_point()
            .encode(
                x='Horsepower:Q',
                y='Miles_per_Gallon:Q',
                color='Origin:N' 
            ).facet('Origin:N')
    )
    facet
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Objetivo: Generalizar a interatividade criando controles deslizantes que alteram a visualização em tempo real.

    Tarefa: Crie um gráfico de dispersão que colora os pontos de vermelho se Horsepower for maior que um valor limite, e azul caso contrário. Adicione um slider para o usuário controlar esse limite.

    Dicas: Crie um alt.param() com alt.binding_range(). Use alt.condition(alt.datum.Horsepower > param, alt.value('red'), alt.value('blue')) na codificação de cor e adicione o parâmetro com .add_params().

    Solução esperada
    """)
    return


@app.cell
def _(alt, cars):
    slider = alt.binding_range(min=cars['Horsepower'].min(), max=cars['Horsepower'].max(), step=10, name='Limite de HP: ')
    cutoff = alt.param(bind=slider, value=0)
    chart2 = (
        alt.Chart(cars)
            .mark_point()
            .encode(
                x='Horsepower:Q',
                y='Miles_per_Gallon:Q',
                color=alt.condition(alt.datum.Horsepower > cutoff,alt.value('red'),alt.value('blue'))
            ).add_params(cutoff)
    )
    chart2
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(rf"""
    Exercício 10: Gráfico Composto com Seleção Cruzada

        Objetivo: Generalizar a interatividade criando um painel onde a seleção em um gráfico filtra o outro.

        Tarefa: Crie um layout horizontal com dois gráficos: à esquerda, um gráfico de barras da contagem por Origin; à direita, um gráfico de dispersão (Horsepower vs Miles_per_Gallon). Ao clicar em uma barra de Origin, o gráfico de dispersão deve filtrar apenas os carros daquela origem.

        Dicas: Use alt.selection_point(fields=['Origin']). No gráfico de barras, adicione a seleção com .add_params(selection). No gráfico de dispersão, use .transform_filter(selection). Combine com o operador | (horizontal concat) ou alt.hconcat().

        Solução esperada:
    """)
    return


@app.cell
def _(alt, cars):
    selection = alt.selection_point(fields=['Origin'])


    barras = (
        alt.Chart(cars)
            .mark_bar()
            .encode(
                x='Origin:N',
                y='count():Q',
                color=alt.condition(selection, 'Origin:N', alt.value('lightgray'))
            )
            .add_params(selection)
    )


    dispersao = (
        alt.Chart(cars)
            .mark_point()
            .encode(
                x='Horsepower:Q',
                y="Miles_per_Gallon:Q"
            ).transform_filter(selection)
    )


    barras | dispersao
    return


if __name__ == "__main__":
    app.run()
