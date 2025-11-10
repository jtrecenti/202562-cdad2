"""
Shiny app to visualize court decisions data
"""

import plotnine as p9
import pandas as pd
from mizani.labels import percent_format
from shiny import App, ui, render, reactive

dados = pd.read_csv("https://github.com/jtrecenti/main-cdad2/releases/download/data/danos_morais_completa.csv")
dados_filtrado = dados.query("requerente_pf == True and requerido_pj == True").copy()

app_ui = ui.page_sidebar(
    ui.sidebar(
        ui.input_selectize(
            'area_reu', 
            'Área de atuação', 
            choices=dados_filtrado['area_reu'].unique().tolist(),
            selected=dados_filtrado['area_reu'].unique().tolist(),
            multiple=True
        ),
        ui.input_selectize(
            'tipos_decisao', 
            'Tipos de decisão', 
            choices=dados_filtrado['decisao_cat'].unique().tolist(),
            selected=dados_filtrado['decisao_cat'].unique().tolist(),
            multiple=True
        )
    ),
    ui.layout_columns(
        ui.card(
            ui.card_header('Decisões'),
            ui.output_plot('plot_decisao')
        ),
        ui.card(
            ui.card_header('Valores'),
            ui.output_table('table_valor')
        )
    )
)

def server(input, output, session):
    @reactive.calc
    def df_filtrado():
        df = dados_filtrado.copy()
        if len(input.area_reu()) > 0:
            df = df[df['area_reu'].isin(input.area_reu())]
        if len(input.tipos_decisao()) > 0:
            df = df[df['decisao_cat'].isin(input.tipos_decisao())]
        return df
    
    @render.plot
    def plot_decisao():
        df = df_filtrado()
        agg_decisao = df.value_counts(['decisao_cat', 'classe']).reset_index(name='n_decisoes')
        agg_decisao['prop'] = agg_decisao['n_decisoes'] / agg_decisao.groupby('classe')['n_decisoes'].transform('sum')
        p = (
            p9.ggplot(agg_decisao) +
            p9.aes(x='decisao_cat', y='prop', fill='classe') +
            p9.geom_col(position='dodge') +
            p9.theme_minimal() +
            p9.labs(
                title='Distribuição das decisões',
                x='Decisão',
                y='Proporção de decisões',
                fill='Classe'
            ) +
            p9.coord_flip() +
            p9.theme(legend_position='bottom') +
            p9.scale_fill_brewer(type='qual', palette=6) +
            p9.scale_y_continuous(labels=percent_format())
        )
        return p
    
    @render.table
    def table_valor():
        df = df_filtrado()
        amostra_procedente = df[df['decisao_cat'].isin(['Procedente', 'Parcialmente Procedente'])]
        amostra_procedente = amostra_procedente[amostra_procedente['valor_danos_morais'] > 0]
        pd.set_option('display.float_format', lambda x: '%.2f' % x)
        table_data = amostra_procedente.groupby('classe')['valor_danos_morais'].describe().reset_index()
        return table_data

app = App(app_ui, server)
