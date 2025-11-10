"""
Shiny app to visualize probability distributions
"""

import numpy as np
import pandas as pd
import plotnine as p9
from scipy import stats
from shiny import App, ui, render, reactive

# Define available distributions
DISTRIBUTIONS = {
    # Continuous distributions
    "Normal": {"type": "continuous", "params": {"mean": (0, -10, 10, 0.1), "std": (1, 0.1, 5, 0.1)}},
    "Exponential": {"type": "continuous", "params": {"lambda": (1, 0.1, 5, 0.1)}},
    "Uniform": {"type": "continuous", "params": {"a": (0, -5, 5, 0.1), "b": (1, -5, 5, 0.1)}},
    "Gamma": {"type": "continuous", "params": {"alpha": (2, 0.1, 10, 0.1), "beta": (1, 0.1, 5, 0.1)}},
    "Beta": {"type": "continuous", "params": {"alpha": (2, 0.1, 10, 0.1), "beta": (2, 0.1, 10, 0.1)}},
    "Chi-squared": {"type": "continuous", "params": {"df": (2, 1, 20, 1)}},
    "Student-t": {"type": "continuous", "params": {"df": (3, 1, 30, 1)}},
    
    # Discrete distributions
    "Binomial": {"type": "discrete", "params": {"n": (10, 1, 100, 1), "p": (0.5, 0, 1, 0.01)}},
    "Poisson": {"type": "discrete", "params": {"lambda": (3, 0.1, 20, 0.1)}},
    "Geometric": {"type": "discrete", "params": {"p": (0.3, 0.01, 1, 0.01)}},
    "Negative Binomial": {"type": "discrete", "params": {"n": (5, 1, 50, 1), "p": (0.3, 0.01, 1, 0.01)}},
}

app_ui = ui.page_sidebar(
    ui.sidebar(
        ui.input_selectize(
            'distribution', 
            'Distribuição de Probabilidade', 
            choices=list(DISTRIBUTIONS.keys()),
            selected="Normal"
        ),
        ui.input_slider(
            'n_samples',
            'Número de Amostras',
            min=100,
            max=10000,
            value=1000,
            step=100
        )
    ),
    ui.layout_columns(
        ui.card(
            ui.card_header(ui.output_text("plot_title")),
            ui.output_plot('distribution_plot'),
            col_width=9
        ),
        ui.card(
            ui.card_header('Parâmetros'),
            ui.output_ui('parameter_controls'),
            col_width=3
        )
    )
)

def server(input, output, session):
    
    @render.ui
    def parameter_controls():
        dist_name = input.distribution()
        if not dist_name:
            return ui.div()
        
        dist_info = DISTRIBUTIONS[dist_name]
        controls = []
        
        # Add bins control for continuous distributions
        if dist_info["type"] == "continuous":
            controls.append(
                ui.input_slider(
                    'bins',
                    'Número de Bins',
                    min=10,
                    max=100,
                    value=30,
                    step=5
                )
            )
        
        # Add parameter controls
        for param, (default, min_val, max_val, step) in dist_info["params"].items():
            controls.append(
                ui.input_slider(
                    f'param_{param}',
                    param.capitalize(),
                    min=min_val,
                    max=max_val,
                    value=default,
                    step=step
                )
            )
        
        return ui.div(*controls)
    
    @render.text
    def plot_title():
        return f"Distribuição {input.distribution()}"
    
    @reactive.calc
    def generate_samples():
        dist_name = input.distribution()
        if not dist_name:
            return np.array([])
        
        n_samples = input.n_samples()
        dist_info = DISTRIBUTIONS[dist_name]
        
        # Get parameter values from inputs
        params = {}
        for param in dist_info["params"].keys():
            param_input = getattr(input, f'param_{param}', lambda: None)()
            if param_input is not None:
                params[param] = param_input
        
        # Generate samples based on distribution
        np.random.seed(42)  # For reproducibility
        
        if dist_name == "Normal":
            samples = np.random.normal(params.get('mean', 0), params.get('std', 1), n_samples)
        elif dist_name == "Exponential":
            samples = np.random.exponential(1/params.get('lambda', 1), n_samples)
        elif dist_name == "Uniform":
            a, b = params.get('a', 0), params.get('b', 1)
            samples = np.random.uniform(a, b, n_samples)
        elif dist_name == "Gamma":
            samples = np.random.gamma(params.get('alpha', 2), 1/params.get('beta', 1), n_samples)
        elif dist_name == "Beta":
            samples = np.random.beta(params.get('alpha', 2), params.get('beta', 2), n_samples)
        elif dist_name == "Chi-squared":
            samples = np.random.chisquare(params.get('df', 2), n_samples)
        elif dist_name == "Student-t":
            samples = np.random.standard_t(params.get('df', 3), n_samples)
        elif dist_name == "Binomial":
            samples = np.random.binomial(params.get('n', 10), params.get('p', 0.5), n_samples)
        elif dist_name == "Poisson":
            samples = np.random.poisson(params.get('lambda', 3), n_samples)
        elif dist_name == "Geometric":
            samples = np.random.geometric(params.get('p', 0.3), n_samples)
        elif dist_name == "Negative Binomial":
            samples = np.random.negative_binomial(params.get('n', 5), params.get('p', 0.3), n_samples)
        else:
            samples = np.array([])
        
        return samples
    
    @render.plot
    def distribution_plot():
        samples = generate_samples()
        if len(samples) == 0:
            return p9.ggplot()
        
        dist_name = input.distribution()
        dist_info = DISTRIBUTIONS[dist_name]
        
        # Create dataframe
        df = pd.DataFrame({'values': samples})
        
        # Create plot based on distribution type
        if dist_info["type"] == "continuous":
            bins = input.bins() if hasattr(input, 'bins') and input.bins() else 30
            p = (
                p9.ggplot(df, p9.aes(x='values')) +
                p9.geom_histogram(bins=bins, fill='steelblue', alpha=0.7, color='white') +
                p9.theme_minimal() +
                p9.labs(
                    x='Valor',
                    y='Frequência',
                    title=f'Histograma - {dist_name}'
                ) +
                p9.theme(
                    plot_title=p9.element_text(size=14, weight='bold'),
                    axis_title=p9.element_text(size=12)
                )
            )
        else:  # discrete
            # Count frequencies for discrete distributions
            value_counts = df['values'].value_counts().reset_index()
            value_counts.columns = ['values', 'count']
            value_counts = value_counts.sort_values('values')
            
            p = (
                p9.ggplot(value_counts, p9.aes(x='values', y='count')) +
                p9.geom_col(fill='steelblue', alpha=0.7, width=0.8) +
                p9.theme_minimal() +
                p9.labs(
                    x='Valor',
                    y='Frequência',
                    title=f'Gráfico de Barras - {dist_name}'
                ) +
                p9.scale_x_continuous(breaks=range(int(value_counts['values'].min()), 
                                                 int(value_counts['values'].max()) + 1)) +
                p9.theme(
                    plot_title=p9.element_text(size=14, weight='bold'),
                    axis_title=p9.element_text(size=12)
                )
            )
        
        return p

app = App(app_ui, server)
