import pandas as pd

from charts import city_ticket_bar, correlation_heatmap, resolution_histogram


def test_city_chart_returns_finding():
    tickets = pd.read_csv("data/clean/tickets.csv")
    fig, meta = city_ticket_bar(tickets)
    assert fig is not None
    assert meta["top_count"] > 0
    import matplotlib.pyplot as plt
    plt.close(fig)


def test_resolution_histogram():
    tickets = pd.read_csv("data/clean/tickets.csv")
    fig, meta = resolution_histogram(tickets)
    assert meta["median_hours"] > 0
    import matplotlib.pyplot as plt
    plt.close(fig)


def test_correlation_heatmap():
    feat = pd.read_csv("outputs/subscriber_features.csv")
    cols = ["tenure_months", "monthly_charges_inr", "tickets_90d", "usage_3m_avg_gb"]
    fig, meta = correlation_heatmap(feat, cols)
    assert 0 <= meta["max_abs_corr"] <= 1
    import matplotlib.pyplot as plt
    plt.close(fig)