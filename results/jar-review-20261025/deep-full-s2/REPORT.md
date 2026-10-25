# Same-mask external decoder comparison

Development-panel diagnosis. External decoders are fitted once per dataset on original JAR fit records; fixed hyperparameters never see evaluation errors. Three JAR adaptation seeds reuse paired masks and are repeated measurements, not independent datasets or sources.

The controls use train-normalized temporal lag windows (radius 2). Mean is a channel-mean baseline. MICE uses five posterior chained-regression imputations; optional IterativeImputer is deterministic. All are local adaptations; original-author implementations are not claimed.

Expected rows: 336; completed: 336; failed: 0.

| Dataset | Selector | Decoder | NMAE | JAR NMAE | Delta (external − JAR) | Paired rows |
|---|---|---|---:|---:|---:|---:|
| har | asts_jar | brits | 0.284292 | 0.227808 | +0.056485 | 12 |
| har | asts_jar | gain | 1.822174 | 0.227808 | +1.594366 | 12 |
| har | random | brits | 0.296566 | 0.240949 | +0.055617 | 12 |
| har | random | gain | 1.814522 | 0.240949 | +1.573573 | 12 |
| metro_traffic | asts_jar | brits | 0.150193 | 0.080762 | +0.069431 | 12 |
| metro_traffic | asts_jar | gain | 0.308319 | 0.080762 | +0.227557 | 12 |
| metro_traffic | random | brits | 0.184213 | 0.110093 | +0.074119 | 12 |
| metro_traffic | random | gain | 0.323593 | 0.110093 | +0.213500 | 12 |
| movement_rss | asts_jar | brits | 0.417125 | 0.298288 | +0.118837 | 12 |
| movement_rss | asts_jar | gain | 0.452472 | 0.298288 | +0.154185 | 12 |
| movement_rss | random | brits | 0.305133 | 0.257256 | +0.047877 | 12 |
| movement_rss | random | gain | 0.329691 | 0.257256 | +0.072435 | 12 |
| occupancy_detection | asts_jar | brits | 0.266593 | 0.023233 | +0.243359 | 12 |
| occupancy_detection | asts_jar | gain | 0.306125 | 0.023233 | +0.282892 | 12 |
| occupancy_detection | random | brits | 0.278515 | 0.025995 | +0.252520 | 12 |
| occupancy_detection | random | gain | 0.331992 | 0.025995 | +0.305997 | 12 |
| room_occupancy | asts_jar | brits | 0.091034 | 0.038067 | +0.052967 | 12 |
| room_occupancy | asts_jar | gain | 0.209906 | 0.038067 | +0.171839 | 12 |
| room_occupancy | random | brits | 0.084446 | 0.037710 | +0.046736 | 12 |
| room_occupancy | random | gain | 0.207212 | 0.037710 | +0.169502 | 12 |
| seoul_bike | asts_jar | brits | 0.242127 | 0.135941 | +0.106186 | 12 |
| seoul_bike | asts_jar | gain | 0.445763 | 0.135941 | +0.309822 | 12 |
| seoul_bike | random | brits | 0.263699 | 0.146807 | +0.116892 | 12 |
| seoul_bike | random | gain | 0.470084 | 0.146807 | +0.323277 | 12 |
| tetouan_power | asts_jar | brits | 0.220832 | 0.066628 | +0.154204 | 12 |
| tetouan_power | asts_jar | gain | 0.395784 | 0.066628 | +0.329156 | 12 |
| tetouan_power | random | brits | 0.237155 | 0.075247 | +0.161908 | 12 |
| tetouan_power | random | gain | 0.390814 | 0.075247 | +0.315567 | 12 |

Do not compare unequal completion sets. Inspect failure rows before drawing rankings. GAIN/BRITS labels denote documented local adaptations of their core objectives, not author-release results. Smoke uses four deep updates and is solely a functionality check; full uses 256. Different JAR continuation checkpoints do not constitute independent external-decoder training repeats.
