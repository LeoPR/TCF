"""Shared Shaper cases: dataset, table, size, seed, order, stratum, paired field."""

SCENARIOS = [
    ("adult-census", "adult", 100, 219, "random", "class", "education"),
    (
        "ibge-municipios",
        "municipios",
        1000,
        53,
        "sorted:uf_sigla",
        "uf_sigla",
        "regiao_nome",
    ),
    ("wine-quality", "wine", 20, 301, "natural", "variant", "quality"),
    ("beijing-pm25", "beijing_pm25", 365, 918, "random", "cbwd", "pm2.5"),
    ("online-retail", "online_retail", 250, 317, "random", "Country", "Quantity"),
    ("tpch-sf001", "orders", 200, 629, "random", "o_orderstatus", "o_orderpriority"),
]
