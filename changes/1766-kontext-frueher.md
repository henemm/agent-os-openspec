bump: minor
### Changed — Sitzungen früher frisch (#1766)

- Kontext-Schnitt ab 60.000 statt 75.000 Token über dem Grundkontext; der Hinweis während der Arbeit kommt alle 20.000 statt 50.000 Token erneut. Zurück: `context_budget.growth_tokens: 75000`.
- Der Grundkontext kommt aus der ersten Antwort im Gesprächsprotokoll, nicht mehr aus der ersten (oft späten) Messung.
- `token_tag.py` zeigt je Tag den Anteil der Hauptsitzungen mit über 160.000 Token.
