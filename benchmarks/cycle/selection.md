# Reference model selection

The rolling comparison selected the following policies before future outcomes were opened. The package uses the local model by default. The separate research option uses aggregate parameters fitted on the noncommercial research panel.

- Local draft model uses D1w on 3–9 settled posts and D6 on 10+. Account-local day-one forecasts use the matched growth estimate.
- Research drafts use D9. The research update uses U9 with current engagement and five complete preceding engagement rows. Otherwise it uses U4 with two observations and five matched pairs, or U3w for views alone. Other platforms, paid profiles, nonstandard horizons, exact hourly starts and the existing media-selection path remain outside the experiment.
- Freeze a final fit on the combined training and development examples with observed outcomes through January 31. Evaluate the pooled research and local draft routes separately against the matched baseline. Report the comparison of the research model with the local estimate too. For a route that fails the original aggregate acceptance rule keep the matched baseline for that route. No additional fitting or threshold changes based on final results.
- The views-only and five-observation checks are diagnostics on overlapping cases. They are reported separately and are never added to primary sample sizes. The trained models use calendar readings. With early updates their evaluation omits the pre-publication judgment. Draft inputs include no estimate of realized audience engagement.
