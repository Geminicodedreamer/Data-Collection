# ASTS/JAR controlled synergy development measurements

Fixed code: `d67de31f2c15c0989cb1893658f2c75b639a5358`. 1568/1568 pilot trajectories, 0 failed/missing records. All matched-state and trajectory verifications passed.

All arms buy the same floor(40% × native units), with unit costs, identical prefix counts and fees. Models and thresholds are separately identified. Lower NMAE and rho are better. Each dataset has two jointly held-out development records and selection seeds 0/1. Adapted conditions average all three matched continuation seeds.

## Registered global selection

Selected `asts_jar` with `random_control`: macro normalized NMAE **0.922982** (original frozen Random = 1).

This selects one global combination over all seven datasets. It does not select a different method per dataset or establish test/SOTA superiority.

| Dataset | Random frozen NMAE | Full frozen NMAE | ASTS frozen NMAE | JAR-feedback frozen NMAE | Selected NMAE | Selected rho |
|---|---:|---:|---:|---:|---:|---:|
| har | 0.2426612 | 0.2473429 | 0.2296248 | 0.2231142 | 0.2278078 | 7.50553 |
| metro_traffic | 0.1166802 | 0.1288638 | 0.0883528 | 0.0624072 | 0.0807621 | 3264.73 |
| movement_rss | 0.2593881 | 0.2509519 | 0.2974794 | 0.2871123 | 0.2982877 | 2.72238 |
| occupancy_detection | 0.0260212 | 0.0499698 | 0.0232452 | 0.0241788 | 0.0232335 | 4.24786 |
| room_occupancy | 0.0353445 | 0.1329649 | 0.0364314 | 0.0361896 | 0.0380668 | 25263.7 |
| seoul_bike | 0.1481445 | 0.2925515 | 0.1367795 | 0.2712556 | 0.1359405 | 2.71186 |
| tetouan_power | 0.0840795 | 0.1509216 | 0.0753695 | 0.0974472 | 0.0666278 | 4.99368 |

## All 24 global combinations

| Decoder | Selector | Normalized NMAE | Macro rho | Eligible |
|---|---|---:|---:|---|
| random_control | asts_jar | 0.922982 | 4078.66 | True |
| mask_mixture | asts_jar | 0.930093 | 4226.21 | True |
| frozen | asts_jar | 0.942016 | 6655.33 | True |
| mask_mixture | asts_jar_planned | 0.966002 | 5623.93 | True |
| random_control | asts_jar_planned | 0.976820 | 5269.57 | True |
| random_control | random | 0.982874 | 6105.55 | True |
| frozen | asts_jar_planned | 0.983184 | 8082.8 | True |
| random_control | asts_jar_feedback_planned | 0.984159 | 4242.46 | True |
| mask_mixture | asts_jar_feedback_planned | 0.985490 | 4735.22 | True |
| mask_mixture | random | 0.988695 | 6066.04 | True |
| frozen | asts_jar_feedback_planned | 0.999032 | 6097.49 | True |
| frozen | random | 1.000000 | 7418.28 | True |
| mask_mixture | asts_jar_feedback_complementary | 1.000908 | 4374.44 | True |
| random_control | asts_jar_feedback_complementary | 1.017989 | 4394.98 | True |
| frozen | asts_jar_feedback_complementary | 1.022843 | 6317.72 | True |
| random_control | asts_jar_feedback | 1.035700 | 4638.94 | True |
| mask_mixture | asts_jar_feedback | 1.045715 | 4499.39 | True |
| frozen | asts_jar_feedback | 1.072043 | 8097.87 | True |
| random_control | jar_full_complementary | 1.473755 | 1319.82 | True |
| mask_mixture | jar_full_complementary | 1.527734 | 1439.35 | True |
| mask_mixture | jar_full | 1.560135 | 1119.92 | True |
| frozen | jar_full_complementary | 1.619846 | 2595.1 | True |
| frozen | jar_full | 1.791896 | 2709.08 | True |
| random_control | jar_full | 1.799330 | 1022.25 | True |

## Frozen-model mechanism contrasts

Treatment minus control; negative NMAE/rho differences favor treatment. All contrasts and adaptations are in CSV/JSON.

| Dataset | Contrast | NMAE delta | Relative delta | Rho delta |
|---|---|---:|---:|---:|
| har | ASTS_vs_Random | -0.0130364 | -6.10% | +0.313261 |
| har | Full_vs_Random | +0.0046817 | +12.05% | -1.51129 |
| har | complementarity_Full | -0.0089636 | -8.52% | +0.163463 |
| har | complementarity_feedback | -0.0188938 | -4.75% | -2.13438 |
| har | feedback_direct | -0.0065106 | -4.11% | -0.144202 |
| har | feedback_planned | +0.0016169 | +1.40% | +0.990102 |
| har | planning_feedback | +0.0188998 | +14.57% | +0.376109 |
| har | planning_original_ASTS | +0.0107723 | +8.07% | -0.758195 |
| metro_traffic | ASTS_vs_Random | -0.0283274 | -23.12% | +3634.36 |
| metro_traffic | Full_vs_Random | +0.0121836 | +8.13% | +5152.36 |
| metro_traffic | complementarity_Full | +0.0986992 | +74.27% | -15204.8 |
| metro_traffic | complementarity_feedback | +0.0046367 | +6.80% | +1139.69 |
| metro_traffic | feedback_direct | -0.0259456 | -29.44% | +6010.42 |
| metro_traffic | feedback_planned | +0.0122728 | +10.77% | +904.233 |
| metro_traffic | planning_feedback | +0.0546088 | +85.77% | -7097.07 |
| metro_traffic | planning_original_ASTS | +0.0163904 | +22.29% | -1990.89 |
| movement_rss | ASTS_vs_Random | +0.0380914 | +15.24% | +0.419936 |
| movement_rss | Full_vs_Random | -0.0084361 | -3.02% | -0.339383 |
| movement_rss | complementarity_Full | -0.0067438 | -2.61% | -0.0776088 |
| movement_rss | complementarity_feedback | +0.0015962 | +0.75% | +0.0499244 |
| movement_rss | feedback_direct | -0.0103671 | -3.01% | -0.154895 |
| movement_rss | feedback_planned | +0.0007915 | +1.05% | -0.0700563 |
| movement_rss | planning_feedback | -0.0412436 | -12.22% | -0.723065 |
| movement_rss | planning_original_ASTS | -0.0524023 | -15.02% | -0.807904 |
| occupancy_detection | ASTS_vs_Random | -0.0027760 | -8.76% | -0.295888 |
| occupancy_detection | Full_vs_Random | +0.0239487 | +95.99% | +4.17219 |
| occupancy_detection | complementarity_Full | -0.0195460 | -37.91% | -3.67623 |
| occupancy_detection | complementarity_feedback | +0.0001738 | -2.59% | +0.153955 |
| occupancy_detection | feedback_direct | +0.0009336 | +10.44% | +1.9666 |
| occupancy_detection | feedback_planned | +0.0002125 | +0.49% | -0.280344 |
| occupancy_detection | planning_feedback | +0.0001051 | -1.93% | -1.85642 |
| occupancy_detection | planning_original_ASTS | +0.0008263 | +6.03% | +0.390528 |
| room_occupancy | ASTS_vs_Random | +0.0010869 | +6.88% | -8974.62 |
| room_occupancy | Full_vs_Random | +0.0976204 | +243.77% | -38128.8 |
| room_occupancy | complementarity_Full | +0.0003580 | -12.62% | +14416.3 |
| room_occupancy | complementarity_feedback | +0.0028794 | +5.18% | +402.116 |
| room_occupancy | feedback_direct | -0.0002418 | -1.29% | +4079.71 |
| room_occupancy | feedback_planned | -0.0053279 | -13.47% | -14802.7 |
| room_occupancy | planning_feedback | -0.0029460 | -7.01% | -6898.1 |
| room_occupancy | planning_original_ASTS | +0.0021401 | +6.71% | +11984.3 |
| seoul_bike | ASTS_vs_Random | -0.0113650 | -7.53% | +0.532334 |
| seoul_bike | Full_vs_Random | +0.1444070 | +95.41% | +1.91158 |
| seoul_bike | complementarity_Full | -0.1305732 | -40.25% | -1.82591 |
| seoul_bike | complementarity_feedback | +0.0130721 | +8.97% | +0.160406 |
| seoul_bike | feedback_direct | +0.1344761 | +98.08% | +2.90935 |
| seoul_bike | feedback_planned | +0.0108955 | +7.06% | -0.148597 |
| seoul_bike | planning_feedback | -0.1109096 | -40.82% | -3.40541 |
| seoul_bike | planning_original_ASTS | +0.0126710 | +9.60% | -0.347468 |
| tetouan_power | ASTS_vs_Random | -0.0087100 | -10.14% | -1.31791 |
| tetouan_power | Full_vs_Random | +0.0668421 | +79.13% | +7.81581 |
| tetouan_power | complementarity_Full | -0.0306795 | -18.68% | -3.96293 |
| tetouan_power | complementarity_feedback | +0.0018721 | +4.86% | +1.57158 |
| tetouan_power | feedback_direct | +0.0220777 | +27.75% | +3.05576 |
| tetouan_power | feedback_planned | +0.0054708 | +8.17% | +0.788635 |
| tetouan_power | planning_feedback | -0.0058868 | -0.69% | -1.89333 |
| tetouan_power | planning_original_ASTS | +0.0107201 | +14.34% | +0.373794 |

## Mixed masks versus matched random continuation on fixed layouts

These comparisons hold final masks fixed across decoder conditions, so their error differences isolate reconstruction changes at that layout. They distinguish mask mixture from the shared effect of extra continuation updates.

| Dataset | Fixed selector | NMAE delta | Relative delta | Rho delta | Same mask |
|---|---|---:|---:|---:|---:|
| har | asts_jar | +0.0002424 | +0.78% | +0.0178375 | 100% |
| har | asts_jar_feedback | +0.0000979 | +0.85% | +0.015981 | 100% |
| har | random | +0.0002629 | +0.81% | +0.00951206 | 100% |
| metro_traffic | asts_jar | +0.0000260 | -0.01% | -967.548 | 100% |
| metro_traffic | asts_jar_feedback | -0.0001176 | -0.64% | -1798.59 | 100% |
| metro_traffic | random | +0.0004402 | +0.38% | -91.5093 | 100% |
| movement_rss | asts_jar | +0.0007114 | +0.24% | +0.0110968 | 100% |
| movement_rss | asts_jar_feedback | +0.0004515 | +0.14% | +0.011134 | 100% |
| movement_rss | random | +0.0000236 | +0.01% | +0.000916515 | 100% |
| occupancy_detection | asts_jar | +0.0000943 | +0.31% | +0.00897609 | 100% |
| occupancy_detection | asts_jar_feedback | -0.0000447 | -0.23% | -0.0340298 | 100% |
| occupancy_detection | random | +0.0002431 | +1.08% | +0.0182634 | 100% |
| room_occupancy | asts_jar | +0.0003593 | +1.19% | +2000.07 | 100% |
| room_occupancy | asts_jar_feedback | -0.0000510 | +1.23% | +820.989 | 100% |
| room_occupancy | random | -0.0004516 | +0.02% | -185.391 | 100% |
| seoul_bike | asts_jar | -0.0002708 | -0.21% | -0.0394481 | 100% |
| seoul_bike | asts_jar_feedback | +0.0035517 | +1.31% | +0.170345 | 100% |
| seoul_bike | random | +0.0009188 | +0.59% | -0.0172169 | 100% |
| tetouan_power | asts_jar | +0.0028463 | +4.29% | +0.326226 | 100% |
| tetouan_power | asts_jar_feedback | +0.0040493 | +4.93% | +0.603988 | 100% |
| tetouan_power | random | +0.0027772 | +3.79% | +0.367391 | 100% |

## Matched-state probes for the selected global combination

Every action is selected from the identical pre-action state before truth is revealed. Four random batches form one local mean. Positive direct/remaining advantage improves NMAE; negative after-NMAE delta favors the selected action. Origins and target fractions remain separate.

| Dataset | State origin | Target paid | After NMAE minus random | Direct advantage | Unpurchased reconstruction advantage |
|---|---|---:|---:|---:|---:|
| har | common_initial | 0% | +0.0461466 | -0.0014094 | -0.0447372 |
| har | jar_full | 20% | +0.0097156 | -0.0058318 | -0.0038838 |
| har | random | 20% | +0.0063872 | +0.0040759 | -0.0104631 |
| metro_traffic | common_initial | 0% | +0.1225073 | +0.0022634 | -0.1247706 |
| metro_traffic | jar_full | 20% | +0.0270781 | +0.0043735 | -0.0314516 |
| metro_traffic | random | 20% | -0.0173182 | +0.0145301 | +0.0027881 |
| movement_rss | common_initial | 0% | -0.0148387 | -0.0011278 | +0.0159665 |
| movement_rss | jar_full | 20% | +0.0199671 | -0.0149243 | -0.0050428 |
| movement_rss | random | 20% | +0.0015899 | +0.0017691 | -0.0033590 |
| occupancy_detection | common_initial | 0% | +0.3720709 | -0.0089154 | -0.3631555 |
| occupancy_detection | jar_full | 20% | +0.0325416 | +0.0062378 | -0.0387793 |
| occupancy_detection | random | 20% | +0.0048263 | +0.0015582 | -0.0063845 |
| room_occupancy | common_initial | 0% | +0.0560010 | +0.0262107 | -0.0822116 |
| room_occupancy | jar_full | 20% | +0.0109685 | +0.0046057 | -0.0155742 |
| room_occupancy | random | 20% | +0.0068119 | +0.0000284 | -0.0068403 |
| seoul_bike | common_initial | 0% | +0.1743950 | +0.0008333 | -0.1752282 |
| seoul_bike | jar_full | 20% | +0.0531813 | -0.0023089 | -0.0508724 |
| seoul_bike | random | 20% | +0.0318350 | +0.0014594 | -0.0332943 |
| tetouan_power | common_initial | 0% | +0.1739572 | -0.0102493 | -0.1637080 |
| tetouan_power | jar_full | 20% | +0.1006541 | -0.0088605 | -0.0917937 |
| tetouan_power | random | 20% | +0.0388744 | -0.0084504 | -0.0304240 |

## Identity, failures and interpretation

Independent training audit: 42 checkpoints, 21 matched pairs, 10,752 reconstructed masks; all prior and impact-head arrays unchanged. Historical frozen Random/Full controls: 52 trajectories have exactly identical masks, predictions, reference arrays, NMAE and rho.

The prior failed registration is archived: Seoul's old development record overlapped the configured ASTS training list; the user authorized the jointly held-out replacement panel before this study. No failed sample was replaced based on outcomes.

Room columns_1/columns_3 and metro columns_1 retain their original 1e-6 threshold floors. Rho can therefore be dominated by small raw errors; group errors are retained for every trajectory.

Feedback layouts preserve ASTS initialization and geometry but use a different, explicitly registered JAR residual objective. Direct ASTS masks reproduce its native tile quotas; the wrapped prefix order is not claimed as the original ASTS online strategy.

Covariance discount is a candidate-construction heuristic. Adaptation keeps impact weights fixed, but changed hidden representations can affect scores; acquisition changes under adapted decoders do not isolate decoder changes unless paid masks are fixed.

The common fresh-conditioned-worlds sampler is a new controlled protocol, not a reproduction of the old Table 4 sampler. No INLA/R call, extra parameter search, expanded/test run or paper change was performed.
