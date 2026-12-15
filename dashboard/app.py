from dash import Dash, dcc, html, Input, Output, callback
import pandas as pd
from pathlib import Path
import plotly.express as px


# Dash-Anwendung
app = Dash(__name__)

# Daten einlesen
BASE_DIR = Path(__file__).resolve().parent.parent

df = pd.read_csv(
    BASE_DIR / "outputs" / "orders_analysis.csv"
)
df["order_purchase_timestamp"] = pd.to_datetime(
    df["order_purchase_timestamp"]
)

df["purchase_month"] = (
    df["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()
)


# Dashboard-Layout
app.layout = html.Div([
    html.H1("Logistik Dashboard"),

    dcc.Tabs([

        # Tab 1: Logistik-Performance
        dcc.Tab(label="Logistik-Performance", children=[
            html.H2("Logistik im Überblick"),

            # Jahresfilter
            html.Div([
                html.Label("Kaufjahr auswählen:"),

                dcc.Dropdown(
                    options=[
                        {"label": "Alle Jahre", "value": "all"},
                        {"label": "2017", "value": 2017},
                        {"label": "2018", "value": 2018}
                    ],
                    value="all",
                    clearable=False,
                    id="year-filter"
                )
            ], style={"width": "250px", "margin": "20px"}),

            # Versandart-Filter
                html.Div([
                    html.Label("Versandart auswählen:"),

                    dcc.Dropdown(
                        options=[
                            {"label": "Alle Versandarten", "value": "all"},
                            {"label": "Innerhalb Bundesstaat", "value": False},
                            {"label": "Zwischen Bundesstaaten", "value": True}
                        ],
                        value="all",
                        clearable=False,
                        id="shipping-filter"
                    )
                ], style={"width": "250px", "margin": "20px"}),

                            # KPI-Karten
                            html.Div([
                                html.Div([
                                    html.H3("Bestellungen"),
                                    html.H2(id="kpi-orders")
                                ], className="kpi-card"),

                                html.Div([
                                    html.H3("Ø Lieferdauer"),
                                    html.H2(id="kpi-delivery")
                                ], className="kpi-card"),

                                html.Div([
                                    html.H3("Verspätungsquote"),
                                    html.H2(id="kpi-late")
                                ], className="kpi-card"),

                                html.Div([
                                    html.H3("Schlechte Bewertungen"),
                                    html.H2(id="kpi-bad")
                                ], className="kpi-card")

                            ], className="kpi-container"),

            # Durchschnittliche Lieferdauer nach Versandart
            dcc.Graph(id="delivery-chart"),
            # Verspätungsquote im Zeitverlauf
            dcc.Graph(id="late-trend-chart")

        ]),

        # Tab 2: Kundenzufriedenheit
        dcc.Tab(label="Kundenzufriedenheit", children=[
            html.H2("Bewertungen und Lieferdauer")
        ])

    ])
])


# KPI-Karten bei Änderung des Jahresfilters aktualisieren
@callback(
    Output("kpi-orders", "children"),
    Output("kpi-delivery", "children"),
    Output("kpi-late", "children"),
    Output("kpi-bad", "children"),
    Output("delivery-chart", "figure"),
    Output("late-trend-chart", "figure"),
    Input("year-filter", "value"),
    Input("shipping-filter", "value")
)

def update_kpis(year, shipping):

    # Nach Kaufjahr filtern
    if year == "all":
        filtered = df
    else:
        filtered = df[df["purchase_year"] == year]

    # Nach Versandart filtern
    if shipping != "all":
        filtered = filtered[filtered["interstate"] == shipping]

    # Kennzahlen berechnen
    n_orders = filtered["order_id"].nunique()
    avg_delivery = filtered["delivery_days"].mean()
    share_late = filtered["late"].mean() * 100
    share_bad = filtered["bad_review"].mean() * 100

    # Durchschnittliche Lieferdauer nach Versandart
    delivery_by_shipping = (
        filtered.groupby("interstate", as_index=False)
        ["delivery_days"].mean()
    )

    delivery_by_shipping["Versandart"] = (
        delivery_by_shipping["interstate"].map({
            False: "Innerhalb Bundesstaat",
            True: "Zwischen Bundesstaaten"
        })
    )

    fig_delivery = px.bar(
        delivery_by_shipping,
        x="Versandart",
        y="delivery_days",
        title="Durchschnittliche Lieferdauer nach Versandart",
        labels={"delivery_days": "Lieferdauer (Tage)"},
        text_auto=".2f"
    )

    # Verspätungsquote nach Kaufmonat
    late_by_month = (
    filtered.groupby("purchase_month", as_index=False)
    .agg(
        n_orders=("order_id", "count"),
        share_late=("late", "mean")
    )
    )

    late_by_month["share_late"] *= 100

    fig_late = px.line(
    late_by_month,
    x="purchase_month",
    y="share_late",
    markers=True,
    title="Verspätungsquote im Zeitverlauf",
    labels={
        "purchase_month": "Kaufmonat",
        "share_late": "Verspätungsquote (%)"
    },
    hover_data=["n_orders"]
    )

    fig_late.update_yaxes(rangemode="tozero")

    return (
    f"{n_orders:,}".replace(",", "."),
    f"{avg_delivery:.2f} Tage",
    f"{share_late:.2f} %",
    f"{share_bad:.2f} %",
    fig_delivery,
    fig_late
)


if __name__ == '__main__':
    app.run(debug=True)