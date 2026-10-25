# Same-mask external decoder comparison

Development-panel diagnosis. External decoders are fitted once per dataset on original JAR fit records; fixed hyperparameters never see evaluation errors. Three JAR adaptation seeds reuse paired masks and are repeated measurements, not independent datasets or sources.

The controls use train-normalized temporal lag windows (radius 2). Mean is a channel-mean baseline. MICE uses five posterior chained-regression imputations; optional IterativeImputer is deterministic. All are local adaptations; original-author implementations are not claimed.

Expected rows: 840; completed: 840; failed: 0.

| Dataset | Selector | Decoder | NMAE | JAR NMAE | Delta (external − JAR) | Paired rows |
|---|---|---|---:|---:|---:|---:|
| har | asts_jar | knn | 0.235890 | 0.227808 | +0.008083 | 12 |
| har | asts_jar | mean | 0.348307 | 0.227808 | +0.120499 | 12 |
| har | asts_jar | mice | 0.156302 | 0.227808 | -0.071506 | 12 |
| har | asts_jar | softimpute | 0.148897 | 0.227808 | -0.078910 | 12 |
| har | asts_jar | weighted_knn | 0.234704 | 0.227808 | +0.006896 | 12 |
| har | random | knn | 0.243949 | 0.240949 | +0.003000 | 12 |
| har | random | mean | 0.361624 | 0.240949 | +0.120675 | 12 |
| har | random | mice | 0.202623 | 0.240949 | -0.038326 | 12 |
| har | random | softimpute | 0.187470 | 0.240949 | -0.053479 | 12 |
| har | random | weighted_knn | 0.243462 | 0.240949 | +0.002513 | 12 |
| metro_traffic | asts_jar | knn | 0.268476 | 0.080762 | +0.187714 | 12 |
| metro_traffic | asts_jar | mean | 0.349198 | 0.080762 | +0.268436 | 12 |
| metro_traffic | asts_jar | mice | 0.113056 | 0.080762 | +0.032293 | 12 |
| metro_traffic | asts_jar | softimpute | 0.121744 | 0.080762 | +0.040982 | 12 |
| metro_traffic | asts_jar | weighted_knn | 0.278898 | 0.080762 | +0.198136 | 12 |
| metro_traffic | random | knn | 0.301568 | 0.110093 | +0.191474 | 12 |
| metro_traffic | random | mean | 0.386954 | 0.110093 | +0.276861 | 12 |
| metro_traffic | random | mice | 0.156313 | 0.110093 | +0.046220 | 12 |
| metro_traffic | random | softimpute | 0.179912 | 0.110093 | +0.069818 | 12 |
| metro_traffic | random | weighted_knn | 0.313654 | 0.110093 | +0.203561 | 12 |
| movement_rss | asts_jar | knn | 0.444846 | 0.298288 | +0.146558 | 12 |
| movement_rss | asts_jar | mean | 0.510700 | 0.298288 | +0.212413 | 12 |
| movement_rss | asts_jar | mice | 0.441498 | 0.298288 | +0.143210 | 12 |
| movement_rss | asts_jar | softimpute | 0.470356 | 0.298288 | +0.172068 | 12 |
| movement_rss | asts_jar | weighted_knn | 0.443956 | 0.298288 | +0.145668 | 12 |
| movement_rss | random | knn | 0.314388 | 0.257256 | +0.057132 | 12 |
| movement_rss | random | mean | 0.450662 | 0.257256 | +0.193406 | 12 |
| movement_rss | random | mice | 0.309582 | 0.257256 | +0.052326 | 12 |
| movement_rss | random | softimpute | 0.318031 | 0.257256 | +0.060775 | 12 |
| movement_rss | random | weighted_knn | 0.312422 | 0.257256 | +0.055166 | 12 |
| occupancy_detection | asts_jar | knn | 0.176094 | 0.023233 | +0.152861 | 12 |
| occupancy_detection | asts_jar | mean | 0.421365 | 0.023233 | +0.398132 | 12 |
| occupancy_detection | asts_jar | mice | 0.045922 | 0.023233 | +0.022688 | 12 |
| occupancy_detection | asts_jar | softimpute | 0.107378 | 0.023233 | +0.084145 | 12 |
| occupancy_detection | asts_jar | weighted_knn | 0.179768 | 0.023233 | +0.156534 | 12 |
| occupancy_detection | random | knn | 0.258500 | 0.025995 | +0.232505 | 12 |
| occupancy_detection | random | mean | 0.440044 | 0.025995 | +0.414049 | 12 |
| occupancy_detection | random | mice | 0.114214 | 0.025995 | +0.088219 | 12 |
| occupancy_detection | random | softimpute | 0.151006 | 0.025995 | +0.125010 | 12 |
| occupancy_detection | random | weighted_knn | 0.263906 | 0.025995 | +0.237911 | 12 |
| room_occupancy | asts_jar | knn | 0.079823 | 0.038067 | +0.041756 | 12 |
| room_occupancy | asts_jar | mean | 0.406672 | 0.038067 | +0.368605 | 12 |
| room_occupancy | asts_jar | mice | 0.145813 | 0.038067 | +0.107746 | 12 |
| room_occupancy | asts_jar | softimpute | 0.101365 | 0.038067 | +0.063299 | 12 |
| room_occupancy | asts_jar | weighted_knn | 0.079192 | 0.038067 | +0.041125 | 12 |
| room_occupancy | random | knn | 0.078655 | 0.037710 | +0.040945 | 12 |
| room_occupancy | random | mean | 0.398008 | 0.037710 | +0.360298 | 12 |
| room_occupancy | random | mice | 0.138576 | 0.037710 | +0.100866 | 12 |
| room_occupancy | random | softimpute | 0.098242 | 0.037710 | +0.060532 | 12 |
| room_occupancy | random | weighted_knn | 0.079690 | 0.037710 | +0.041980 | 12 |
| seoul_bike | asts_jar | knn | 0.219661 | 0.135941 | +0.083721 | 12 |
| seoul_bike | asts_jar | mean | 0.486973 | 0.135941 | +0.351033 | 12 |
| seoul_bike | asts_jar | mice | 0.263520 | 0.135941 | +0.127580 | 12 |
| seoul_bike | asts_jar | softimpute | 0.177135 | 0.135941 | +0.041194 | 12 |
| seoul_bike | asts_jar | weighted_knn | 0.219528 | 0.135941 | +0.083587 | 12 |
| seoul_bike | random | knn | 0.252520 | 0.146807 | +0.105713 | 12 |
| seoul_bike | random | mean | 0.491231 | 0.146807 | +0.344424 | 12 |
| seoul_bike | random | mice | 0.250019 | 0.146807 | +0.103213 | 12 |
| seoul_bike | random | softimpute | 0.191022 | 0.146807 | +0.044215 | 12 |
| seoul_bike | random | weighted_knn | 0.252507 | 0.146807 | +0.105700 | 12 |
| tetouan_power | asts_jar | knn | 0.162160 | 0.066628 | +0.095533 | 12 |
| tetouan_power | asts_jar | mean | 0.449236 | 0.066628 | +0.382608 | 12 |
| tetouan_power | asts_jar | mice | 0.066659 | 0.066628 | +0.000032 | 12 |
| tetouan_power | asts_jar | softimpute | 0.142101 | 0.066628 | +0.075473 | 12 |
| tetouan_power | asts_jar | weighted_knn | 0.162221 | 0.066628 | +0.095593 | 12 |
| tetouan_power | random | knn | 0.189723 | 0.075247 | +0.114476 | 12 |
| tetouan_power | random | mean | 0.442035 | 0.075247 | +0.366788 | 12 |
| tetouan_power | random | mice | 0.111893 | 0.075247 | +0.036646 | 12 |
| tetouan_power | random | softimpute | 0.173313 | 0.075247 | +0.098066 | 12 |
| tetouan_power | random | weighted_knn | 0.190750 | 0.075247 | +0.115504 | 12 |

Do not compare unequal completion sets. Inspect failure rows before drawing rankings. GAIN/BRITS labels denote documented local adaptations of their core objectives, not author-release results. Smoke uses four deep updates and is solely a functionality check; full uses 256. Different JAR continuation checkpoints do not constitute independent external-decoder training repeats.
